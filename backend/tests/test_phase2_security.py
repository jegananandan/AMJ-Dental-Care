from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.config import settings
from app.core.security import create_access_token, create_pdf_download_token
from app.core.ws import ws_manager
from app.models.appointment import Appointment, AppointmentDocument


def _auth_patient(client, email: str) -> tuple[str, dict]:
    captured = {}

    def fake_email(to_email, otp):
        captured["otp"] = otp
        return True, None

    with patch("app.routes.auth.email_service.send_otp_email", side_effect=fake_email):
        r = client.post("/auth/send-otp", json={"email": email})
        assert r.status_code == 200
        user_id = r.json()["user_id"]

    v = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": captured["otp"]})
    assert v.status_code == 200
    token = v.json()["access_token"]
    return user_id, {"Authorization": f"Bearer {token}"}


def _auth_admin(client) -> tuple[str, dict]:
    res = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return token, {"Authorization": f"Bearer {token}"}


# ---------------- 1. Admin WebSocket Authentication ----------------

def test_ws_admin_rejects_unauthenticated_and_invalid_tokens(client):
    # Non-auth message rejected
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "hello"})
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1008

    # Invalid JWT rejected
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": "not-a-valid-jwt"})
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1008

    # Expired JWT rejected
    expired_admin = create_access_token(
        {"sub": "fake-admin-id", "role": "admin"},
        expires_delta=timedelta(seconds=-10),
    )
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": expired_admin})
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1008

    # Patient JWT rejected
    p_id, p_headers = _auth_patient(client, "ws.patient@example.com")
    patient_token = p_headers["Authorization"].split(" ")[1]
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": patient_token})
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
        assert exc.value.code == 1008

    assert len(ws_manager.active_connections) == 0


def test_ws_admin_accepts_valid_admin_and_receives_broadcast(client):
    admin_token, _ = _auth_admin(client)
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": admin_token})
        auth_ack = ws.receive_json()
        assert auth_ack == {"type": "auth_ok"}
        assert len(ws_manager.active_connections) == 1

        # Trigger a booking broadcast via a real booking
        _, p_headers = _auth_patient(client, "ws.trigger@example.com")
        services = client.get("/services").json()
        specialists = client.get("/specialists").json()
        target_date = (date.today() + timedelta(days=7)).isoformat()

        with patch("app.routes.appointments.email_service.send_appointment_confirmation_email", return_value=(True, None)):
            book = client.post(
                "/appointments",
                json={
                    "service_id": services[0]["id"],
                    "specialist_id": specialists[0]["id"],
                    "appointment_date": target_date,
                    "appointment_time": "09:30:00",
                    "patient_full_name": "WS Patient",
                },
                headers=p_headers,
            )
            assert book.status_code == 201

        msg = ws.receive_json()
        assert msg["type"] == "new_appointment"
        assert msg["appointment_id"] == book.json()["id"]


# ---------------- 2. Mobile PDF Download Authentication ----------------

def test_pdf_download_scoped_tokens_and_regeneration(client):
    from tests.conftest import TestingSessionLocal

    p1_id, p1_headers = _auth_patient(client, "pdf.owner@example.com")
    _, p2_headers = _auth_patient(client, "pdf.other@example.com")
    _, a_headers = _auth_admin(client)

    services = client.get("/services").json()
    specialists = client.get("/specialists").json()
    target_date = (date.today() + timedelta(days=8)).isoformat()

    with patch("app.routes.appointments.email_service.send_appointment_confirmation_email", return_value=(True, None)):
        appt1 = client.post(
            "/appointments",
            json={
                "service_id": services[0]["id"],
                "specialist_id": specialists[0]["id"],
                "appointment_date": target_date,
                "appointment_time": "10:30:00",
                "patient_full_name": "PDF Owner",
            },
            headers=p1_headers,
        ).json()
        appt2 = client.post(
            "/appointments",
            json={
                "service_id": services[0]["id"],
                "specialist_id": specialists[0]["id"],
                "appointment_date": target_date,
                "appointment_time": "11:00:00",
                "patient_full_name": "PDF Other",
            },
            headers=p2_headers,
        ).json()

    appt1_id = appt1["id"]
    appt2_id = appt2["id"]

    # No token -> 401
    assert client.get(f"/appointments/{appt1_id}/pdf").status_code == 401

    # Another patient cannot mint token or download
    assert client.post(f"/appointments/{appt1_id}/pdf-token", headers=p2_headers).status_code == 404
    assert client.get(f"/appointments/{appt1_id}/pdf", headers=p2_headers).status_code == 404

    # Owner mints scoped token & downloads PDF
    tok_res = client.post(f"/appointments/{appt1_id}/pdf-token", headers=p1_headers)
    assert tok_res.status_code == 200
    scoped_token = tok_res.json()["download_token"]

    dl_ok = client.get(f"/appointments/{appt1_id}/pdf?download_token={scoped_token}")
    assert dl_ok.status_code == 200
    assert dl_ok.headers["content-type"] == "application/pdf"
    assert dl_ok.content[:4] == b"%PDF"

    # Scoped token for appt1 CANNOT access appt2
    assert client.get(f"/appointments/{appt2_id}/pdf?download_token={scoped_token}").status_code == 401

    # Expired scoped token rejected
    expired_pdf_tok = create_pdf_download_token(p1_id, appt1_id, ttl_seconds=-5)
    assert client.get(f"/appointments/{appt1_id}/pdf?download_token={expired_pdf_tok}").status_code == 401

    # Missing PDF file on disk is regenerated on demand
    db = TestingSessionLocal()
    try:
        doc = db.query(AppointmentDocument).filter(AppointmentDocument.appointment_id == appt1_id).first()
        if doc and doc.file_path and Path(doc.file_path).exists():
            Path(doc.file_path).unlink()
    finally:
        db.close()

    regen_dl = client.get(f"/appointments/{appt1_id}/pdf?download_token={scoped_token}")
    assert regen_dl.status_code == 200
    assert regen_dl.content[:4] == b"%PDF"

    # Admin Dashboard Bearer-token download remains compatible
    adm_dl = client.get(f"/appointments/{appt1_id}/pdf", headers=a_headers)
    assert adm_dl.status_code == 200
    assert adm_dl.content[:4] == b"%PDF"


# ---------------- 3. Booking Concurrency & Partial Unique Index ----------------

def test_booking_concurrency_and_partial_unique_index(client):
    from tests.conftest import TestingSessionLocal

    _, p1_headers = _auth_patient(client, "race1@example.com")
    _, p2_headers = _auth_patient(client, "race2@example.com")
    _, a_headers = _auth_admin(client)

    services = client.get("/services").json()
    specialists = client.get("/specialists").json()
    target_date = (date.today() + timedelta(days=9)).isoformat()
    payload = {
        "service_id": services[0]["id"],
        "specialist_id": specialists[0]["id"],
        "appointment_date": target_date,
        "appointment_time": "16:00:00",
    }

    mock_email = MagicMock(return_value=(True, None))
    # Bypass SELECT-based validate_booking to simulate exact-millisecond race hitting the DB unique index
    with (
        patch("app.routes.appointments.appointment_service.validate_booking", return_value=None),
        patch("app.routes.appointments.email_service.send_appointment_confirmation_email", mock_email),
    ):
        def book(hdrs):
            return client.post("/appointments", json=payload, headers=hdrs)

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(book, p1_headers)
            f2 = pool.submit(book, p2_headers)
            r1, r2 = f1.result(), f2.result()

    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses == [201, 409]
    # Only the single successful booking triggered an email (no email for failed/conflicting 409)
    assert mock_email.call_count == 1

    winner_id = r1.json()["id"] if r1.status_code == 201 else r2.json()["id"]

    # Verify only 1 active row exists for that slot
    db = TestingSessionLocal()
    try:
        active_rows = (
            db.query(Appointment)
            .filter(
                Appointment.appointment_date == date.fromisoformat(target_date),
                Appointment.specialist_id == specialists[0]["id"],
            )
            .all()
        )
        assert len(active_rows) == 1
    finally:
        db.close()

    # Cancel winner -> slot becomes bookable again (partial unique index ignores cancelled/rejected)
    with patch("app.routes.admin.email_service.send_appointment_cancellation_email", return_value=(True, None)):
        assert client.post(f"/admin/appointments/{winner_id}/cancel", headers=a_headers).status_code == 200

    with patch("app.routes.appointments.email_service.send_appointment_confirmation_email", return_value=(True, None)):
        rebook = client.post("/appointments", json=payload, headers=p2_headers)
        assert rebook.status_code == 201
        rebooked_id = rebook.json()["id"]

        # Create a second appointment at 16:30, then try rescheduling it onto 16:00 -> 409 Conflict
        payload2 = {**payload, "appointment_time": "16:30:00"}
        second = client.post("/appointments", json=payload2, headers=p1_headers)
        assert second.status_code == 201
        second_id = second.json()["id"]

    with patch("app.routes.admin.appointment_service.has_conflict", return_value=False):
        resched_conflict = client.post(
            f"/admin/appointments/{second_id}/reschedule",
            json={"new_date": target_date, "new_time": "16:00:00"},
            headers=a_headers,
        )
        assert resched_conflict.status_code == 409

    # Reject rebooked_id -> slot 16:00 can be booked again
    with patch("app.routes.admin.email_service.send_appointment_rejection_email", return_value=(True, None)):
        assert client.post(f"/admin/appointments/{rebooked_id}/reject", json={"reason": "Test"}, headers=a_headers).status_code == 200
    with patch("app.routes.appointments.email_service.send_appointment_confirmation_email", return_value=(True, None)):
        assert client.post("/appointments", json=payload, headers=p1_headers).status_code == 201
