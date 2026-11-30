from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from app.core.config import settings
from app.models.patient import PatientProfile
from app.models.user import OTPVerification, User


def _next_open_date(days_ahead: int = 2) -> str:
    return (date.today() + timedelta(days=days_ahead)).isoformat()


def _send_and_extract_otp(client, payload: dict) -> tuple[str, str]:
    """Send OTP via API (asserting dev_otp is NEVER exposed) and read plain OTP from email/whatsapp mock."""
    captured = {}

    def fake_email(to_email, otp):
        captured["otp"] = otp
        return True, None

    def fake_wa(to_number, otp):
        captured["otp"] = otp
        return True

    with (
        patch("app.routes.auth.email_service.send_otp_email", side_effect=fake_email),
        patch("app.routes.auth.whatsapp_service.send_otp", side_effect=fake_wa),
    ):
        res = client.post("/auth/send-otp", json=payload)
        assert res.status_code == 200
        body = res.json()
        assert "dev_otp" not in body
        return body["user_id"], captured["otp"]


def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["timezone"] == "Asia/Kolkata"


def test_patient_otp_auth_and_wrong_otp(client):
    user_id, otp = _send_and_extract_otp(client, {"mobile_number": "9876543210", "country_code": "+91"})

    # Wrong OTP should fail
    bad = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": "000000"})
    assert bad.status_code == 400

    # Correct OTP should succeed
    ok = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": otp})
    assert ok.status_code == 200
    tokens = ok.json()
    assert "access_token" in tokens

    # Patient cannot access admin endpoints
    forbidden = client.get(
        "/admin/stats/dashboard",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert forbidden.status_code == 403


def test_admin_login_and_rbac(client):
    bad = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": "wrong-password"},
    )
    assert bad.status_code == 401

    res = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["admin"]["email"] == settings.ADMIN_EMAIL

    me = client.get("/auth/admin/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == settings.ADMIN_EMAIL


def test_full_appointment_workflow_and_validations(client):
    user_id, otp = _send_and_extract_otp(client, {"mobile_number": "9876500001", "country_code": "+91"})
    token_res = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": otp}).json()
    p_headers = {"Authorization": f"Bearer {token_res['access_token']}"}

    prof = client.put("/patients/profile", json={"full_name": "Aarav Sharma"}, headers=p_headers)
    assert prof.status_code == 200
    assert prof.json()["full_name"] == "Aarav Sharma"

    services = client.get("/services").json()
    specialists = client.get("/specialists").json()
    assert len(services) == 14
    assert len(specialists) >= 1
    service_id = services[0]["id"]
    specialist_id = specialists[0]["id"]

    target_date = _next_open_date(3)
    slots = client.get(
        f"/appointments/slots?appointment_date={target_date}&service_id={service_id}&specialist_id={specialist_id}"
    ).json()
    assert len(slots) > 0
    assert any(s["time"] == "09:00" and s["is_available"] for s in slots)
    assert any(s["time"] == "16:00" and s["is_available"] for s in slots)

    # Prevent past date booking
    past_date = (date.today() - timedelta(days=1)).isoformat()
    past_res = client.post(
        "/appointments",
        json={
            "service_id": service_id,
            "specialist_id": specialist_id,
            "appointment_date": past_date,
            "appointment_time": "09:00:00",
        },
        headers=p_headers,
    )
    assert past_res.status_code == 400

    # Prevent booking outside clinic hours (e.g. 13:30)
    outside_res = client.post(
        "/appointments",
        json={
            "service_id": service_id,
            "specialist_id": specialist_id,
            "appointment_date": target_date,
            "appointment_time": "13:30:00",
        },
        headers=p_headers,
    )
    assert outside_res.status_code == 400

    # Book valid appointment
    book_res = client.post(
        "/appointments",
        json={
            "service_id": service_id,
            "specialist_id": specialist_id,
            "appointment_date": target_date,
            "appointment_time": "09:00:00",
            "patient_notes": "Routine checkup",
        },
        headers=p_headers,
    )
    assert book_res.status_code == 201
    appt = book_res.json()
    assert appt["status"] == "pending"
    appt_id = appt["id"]

    # Prevent double-booking on same slot
    dup_res = client.post(
        "/appointments",
        json={
            "service_id": service_id,
            "specialist_id": specialist_id,
            "appointment_date": target_date,
            "appointment_time": "09:00:00",
        },
        headers=p_headers,
    )
    assert dup_res.status_code == 400

    # Admin login & approve appointment
    adm_res = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    ).json()
    a_headers = {"Authorization": f"Bearer {adm_res['access_token']}"}

    stats = client.get("/admin/stats/dashboard", headers=a_headers).json()
    assert stats["pending_requests"] >= 1

    approve_res = client.post(
        f"/admin/appointments/{appt_id}/approve",
        json={"admin_notes": "Confirmed"},
        headers=a_headers,
    )
    assert approve_res.status_code == 200
    approved_appt = approve_res.json()
    assert approved_appt["status"] == "approved"
    assert len(approved_appt["whatsapp_logs"]) >= 1

    pdf_res = client.get(f"/appointments/{appt_id}/pdf", headers=p_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"

    my_appts = client.get("/appointments", headers=p_headers).json()
    assert any(a["id"] == appt_id and a["status"] == "approved" for a in my_appts)

    new_date = _next_open_date(4)
    resched = client.post(
        f"/admin/appointments/{appt_id}/reschedule",
        json={"new_date": new_date, "new_time": "16:30:00", "reason": "Doctor availability"},
        headers=a_headers,
    )
    assert resched.status_code == 200
    assert resched.json()["status"] == "rescheduled"

    book2 = client.post(
        "/appointments",
        json={
            "service_id": service_id,
            "specialist_id": specialist_id,
            "appointment_date": target_date,
            "appointment_time": "10:00:00",
        },
        headers=p_headers,
    ).json()
    rej = client.post(
        f"/admin/appointments/{book2['id']}/reject",
        json={"reason": "Emergency surgery"},
        headers=a_headers,
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"


def test_email_otp_smtp_cooldown_expiry_and_confirmation_pdf_email(client):
    import base64
    import re
    from tests.conftest import TestingSessionLocal

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_http_client = MagicMock()
    mock_http_client.__enter__.return_value = mock_http_client
    mock_http_client.__exit__.return_value = False
    mock_http_client.post.return_value = mock_response

    with (
        patch.object(settings, "BREVO_API_KEY", "test-brevo-api-key"),
        patch.object(settings, "SMTP_FROM_EMAIL", "clinic@gmail.com"),
        patch("app.services.email_service.httpx.Client", return_value=mock_http_client) as client_cls,
    ):
        # 1. Send Email OTP -> never exposes dev_otp even in DEV_MODE
        res = client.post("/auth/send-otp", json={"email": "patient.email@example.com"})
        assert res.status_code == 200
        body = res.json()
        assert "dev_otp" not in body
        user_id = body["user_id"]

        client_cls.assert_called_once_with(timeout=15.0)
        mock_http_client.post.assert_called_once()
        call_args = mock_http_client.post.call_args
        assert call_args.args[0] == "https://api.brevo.com/v3/smtp/email"
        assert call_args.kwargs["headers"]["api-key"] == "test-brevo-api-key"
        payload = call_args.kwargs["json"]
        assert payload["sender"]["email"] == "clinic@gmail.com"
        assert payload["to"] == [{"email": "patient.email@example.com"}]
        assert "AMJ Dental Care" in payload["subject"]

        # Extract OTP from sent email textContent
        m = re.search(r"(\d{6})", payload["textContent"])
        assert m is not None
        real_otp = m.group(1)

        # 2. Resend cooldown enforced (429 within 60s)
        cooldown_res = client.post("/auth/send-otp", json={"email": "patient.email@example.com"})
        assert cooldown_res.status_code == 429

        # 3. Expired OTP fails verification
        db = TestingSessionLocal()
        try:
            otp_row = (
                db.query(OTPVerification)
                .filter(OTPVerification.user_id == user_id, OTPVerification.is_used == False)
                .first()
            )
            otp_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            otp_row.created_at = datetime.now(timezone.utc) - timedelta(seconds=120)
            db.commit()
        finally:
            db.close()

        exp_res = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": real_otp})
        assert exp_res.status_code == 400
        assert "expired" in exp_res.json()["detail"].lower()

        # 4. Request fresh OTP and verify successfully
        mock_http_client.post.reset_mock()
        res2 = client.post("/auth/send-otp", json={"email": "patient.email@example.com"})
        assert res2.status_code == 200
        assert "dev_otp" not in res2.json()
        payload2 = mock_http_client.post.call_args.kwargs["json"]
        real_otp2 = re.search(r"(\d{6})", payload2["textContent"]).group(1)

        ok = client.post("/auth/verify-otp", json={"user_id": user_id, "otp": real_otp2})
        assert ok.status_code == 200
        tokens = ok.json()
        p_headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        # 5. Book appointment with full patient details -> auto-generates PDF & sends Brevo confirmation
        services = client.get("/services").json()
        specialists = client.get("/specialists").json()
        target_date = _next_open_date(5)

        mock_http_client.post.reset_mock()
        book_res = client.post(
            "/appointments",
            json={
                "service_id": services[0]["id"],
                "specialist_id": specialists[0]["id"],
                "appointment_date": target_date,
                "appointment_time": "16:30:00",
                "patient_notes": "Mild tooth sensitivity",
                "patient_full_name": "Priya Nair",
                "patient_dob": "1996-05-14",
                "patient_age": 30,
                "patient_gender": "Female",
                "patient_mobile_number": "9876543219",
            },
            headers=p_headers,
        )
        assert book_res.status_code == 201
        appt = book_res.json()
        assert appt["email_status"] == "sent"

        # Verify Brevo API call & Base64-encoded PDF attachment for pending booking
        conf_call = mock_http_client.post.call_args
        assert conf_call.args[0] == "https://api.brevo.com/v3/smtp/email"
        conf_payload = conf_call.kwargs["json"]
        assert conf_payload["subject"] == "Appointment Request Received – AMJ Dental Care"
        assert "pending" in conf_payload["textContent"].lower()
        assert conf_payload["to"] == [{"email": "patient.email@example.com"}]
        attachments = conf_payload["attachment"]
        assert len(attachments) == 1
        assert attachments[0]["name"].endswith(".pdf")
        decoded_pdf = base64.b64decode(attachments[0]["content"])
        assert decoded_pdf[:4] == b"%PDF"

        # 5b. Admin Approve -> sends Confirmed email with PDF
        adm_tokens = client.post(
            "/auth/admin/login",
            json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        ).json()
        a_headers = {"Authorization": f"Bearer {adm_tokens['access_token']}"}

        mock_http_client.post.reset_mock()
        app_res = client.post(f"/admin/appointments/{appt['id']}/approve", json={}, headers=a_headers)
        assert app_res.status_code == 200
        app_payload = mock_http_client.post.call_args.kwargs["json"]
        assert app_payload["subject"] == "Appointment Confirmed – AMJ Dental Care"
        assert "confirmed" in app_payload["textContent"].lower()
        assert len(app_payload["attachment"]) == 1

        # 5c. Admin Reschedule -> sends Reschedule email with old & new slot + PDF
        mock_http_client.post.reset_mock()
        new_date = _next_open_date(6)
        resched_res = client.post(
            f"/admin/appointments/{appt['id']}/reschedule",
            json={"new_date": new_date, "new_time": "17:30:00", "reason": "Doctor schedule update"},
            headers=a_headers,
        )
        assert resched_res.status_code == 200
        resched_payload = mock_http_client.post.call_args.kwargs["json"]
        assert resched_payload["subject"] == "Appointment Rescheduled – AMJ Dental Care"
        assert "5:30 PM" in resched_payload["textContent"]
        assert len(resched_payload["attachment"]) == 1

        # 5d. Admin Reject -> sends Rejection email with reason + PDF
        mock_http_client.post.reset_mock()
        rej_res = client.post(
            f"/admin/appointments/{appt['id']}/reject",
            json={"reason": "Clinic maintenance"},
            headers=a_headers,
        )
        assert rej_res.status_code == 200
        rej_payload = mock_http_client.post.call_args.kwargs["json"]
        assert rej_payload["subject"] == "Appointment Update – AMJ Dental Care"
        assert "Clinic maintenance" in rej_payload["textContent"]
        assert len(rej_payload["attachment"]) == 1

        # Verify no duplicate PatientProfile was created
        db = TestingSessionLocal()
        try:
            profiles = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).all()
            assert len(profiles) == 1
            assert profiles[0].full_name == "Priya Nair"
            assert profiles[0].gender == "Female"
        finally:
            db.close()

        # 6. Email failure must NOT undo or duplicate the saved appointment; admin can resend even if PDF missing on disk
        mock_http_client.post.side_effect = RuntimeError("Brevo unreachable")
        fail_book = client.post(
            "/appointments",
            json={
                "service_id": services[0]["id"],
                "specialist_id": specialists[0]["id"],
                "appointment_date": target_date,
                "appointment_time": "17:00:00",
                "patient_full_name": "Priya Nair",
                "patient_dob": "1996-05-14",
                "patient_age": 30,
                "patient_gender": "Female",
                "patient_mobile_number": "9876543219",
            },
            headers=p_headers,
        )
        assert fail_book.status_code == 201
        failed_appt = fail_book.json()
        assert failed_appt["email_status"] == "failed"

        # Simulate ephemeral disk wipe: delete stored PDF before admin resend
        from pathlib import Path
        from app.models.appointment import AppointmentDocument
        db = TestingSessionLocal()
        try:
            doc = db.query(AppointmentDocument).filter(AppointmentDocument.appointment_id == failed_appt["id"]).first()
            if doc and doc.file_path and Path(doc.file_path).exists():
                Path(doc.file_path).unlink()
        finally:
            db.close()

        # Admin resend confirmation email regenerates missing PDF and succeeds once Brevo recovers
        mock_http_client.post.side_effect = None
        mock_http_client.post.reset_mock()
        resend = client.post(
            f"/admin/appointments/{failed_appt['id']}/resend-confirmation-email",
            headers=a_headers,
        )
        assert resend.status_code == 200
        assert resend.json()["success"] is True
        assert resend.json()["email_status"] == "sent"
        resend_payload = mock_http_client.post.call_args.kwargs["json"]
        assert len(resend_payload["attachment"]) == 1
        assert base64.b64decode(resend_payload["attachment"][0]["content"])[:4] == b"%PDF"

        # 7. Admin Cancel & Patient Cancel both send cancellation emails
        mock_http_client.post.reset_mock()
        adm_cancel = client.post(f"/admin/appointments/{failed_appt['id']}/cancel", headers=a_headers)
        assert adm_cancel.status_code == 200
        assert mock_http_client.post.call_args.kwargs["json"]["subject"] == "Appointment Cancelled – AMJ Dental Care"

        # Duplicate admin cancel should NOT send a second email
        mock_http_client.post.reset_mock()
        adm_cancel_dup = client.post(f"/admin/appointments/{failed_appt['id']}/cancel", headers=a_headers)
        assert adm_cancel_dup.status_code == 200
        mock_http_client.post.assert_not_called()

        # Patient cancel
        book3 = client.post(
            "/appointments",
            json={
                "service_id": services[0]["id"],
                "specialist_id": specialists[0]["id"],
                "appointment_date": target_date,
                "appointment_time": "18:00:00",
            },
            headers=p_headers,
        ).json()
        mock_http_client.post.reset_mock()
        pat_cancel = client.delete(f"/appointments/{book3['id']}", headers=p_headers)
        assert pat_cancel.status_code == 204
        assert mock_http_client.post.call_args.kwargs["json"]["subject"] == "Appointment Cancelled – AMJ Dental Care"
