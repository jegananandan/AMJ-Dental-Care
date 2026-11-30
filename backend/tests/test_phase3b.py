from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

from app.core.security import create_access_token
from app.models.notification import Notification
from app.models.patient import PatientProfile
from app.models.service import DentalService
from app.models.user import User
from tests.conftest import TestingSessionLocal


def _seed_users():
    suffix = uuid4().hex[:8]
    db = TestingSessionLocal()
    try:
        admin_user = User(
            id=f"p3b-admin-{suffix}",
            mobile_number=f"97{uuid4().int % 100000000:08d}",
            country_code="+91",
            role="admin",
            is_verified=True,
        )
        patient_a = User(
            id=f"p3b-pat-a-{suffix}",
            mobile_number=f"96{uuid4().int % 100000000:08d}",
            country_code="+91",
            email=f"pat.a.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        patient_b = User(
            id=f"p3b-pat-b-{suffix}",
            mobile_number=f"95{uuid4().int % 100000000:08d}",
            country_code="+91",
            email=f"pat.b.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        db.add_all([admin_user, patient_a, patient_b])
        db.flush()

        profile_a = PatientProfile(
            id=f"p3b-prof-a-{suffix}",
            user_id=patient_a.id,
            full_name="Patient A",
            email=patient_a.email,
        )
        profile_b = PatientProfile(
            id=f"p3b-prof-b-{suffix}",
            user_id=patient_b.id,
            full_name="Patient B",
            email=patient_b.email,
        )
        service = DentalService(
            id=f"p3b-svc-{suffix}",
            name="Scaling & Polishing",
            estimated_duration_minutes=30,
            is_available=True,
        )
        db.add_all([profile_a, profile_b, service])
        db.commit()

        return (
            admin_user.id,
            patient_a.id,
            patient_b.id,
            {"Authorization": f"Bearer {create_access_token({'sub': admin_user.id, 'role': 'admin'})}"},
            {"Authorization": f"Bearer {create_access_token({'sub': patient_a.id, 'role': 'patient'})}"},
            {"Authorization": f"Bearer {create_access_token({'sub': patient_b.id, 'role': 'patient'})}"},
            service.id,
        )
    finally:
        db.close()


def test_notification_list_mark_read_and_mark_all_read(client):
    _, pat_a_id, _, _, pat_a_headers, _, _ = _seed_users()

    db = TestingSessionLocal()
    try:
        n1 = Notification(
            user_id=pat_a_id,
            title="Appointment Request Submitted",
            message="Pending review",
            type="appointment",
            related_appointment_id="appt-1",
            is_read=False,
        )
        n2 = Notification(
            user_id=pat_a_id,
            title="Clinic Update",
            message="Holiday notice",
            type="general",
            related_appointment_id=None,
            is_read=False,
        )
        db.add_all([n1, n2])
        db.commit()
        n1_id = n1.id
    finally:
        db.close()

    list_res = client.get("/notifications", headers=pat_a_headers)
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 2
    assert sum(1 for i in items if not i["is_read"]) == 2

    read_one = client.put(f"/notifications/{n1_id}/read", headers=pat_a_headers)
    assert read_one.status_code == 200

    after_one = client.get("/notifications", headers=pat_a_headers).json()
    assert sum(1 for i in after_one if not i["is_read"]) == 1

    read_all = client.put("/notifications/read-all", headers=pat_a_headers)
    assert read_all.status_code == 200

    after_all = client.get("/notifications", headers=pat_a_headers).json()
    assert sum(1 for i in after_all if not i["is_read"]) == 0


def test_notification_ownership_isolation(client):
    _, pat_a_id, _, _, pat_a_headers, pat_b_headers, _ = _seed_users()

    db = TestingSessionLocal()
    try:
        n_a = Notification(
            user_id=pat_a_id,
            title="Private Update",
            message="Your appointment is confirmed",
            type="appointment",
            is_read=False,
        )
        db.add(n_a)
        db.commit()
        n_a_id = n_a.id
    finally:
        db.close()

    # Unauthenticated access rejected
    assert client.get("/notifications").status_code in (401, 403)

    # Patient B cannot see or mark Patient A's notification
    assert client.get("/notifications", headers=pat_b_headers).json() == []
    assert client.put(f"/notifications/{n_a_id}/read", headers=pat_b_headers).status_code == 404
    assert client.put("/notifications/read-all", headers=pat_b_headers).status_code == 200

    # Patient A's notification remains unread
    pat_a_items = client.get("/notifications", headers=pat_a_headers).json()
    assert len(pat_a_items) == 1
    assert pat_a_items[0]["is_read"] is False


def test_clinic_cancellation_creates_notification_and_handles_failure(client):
    _, _, _, admin_headers, pat_a_headers, _, service_id = _seed_users()
    appt_date = (date.today() + timedelta(days=8)).isoformat()

    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        book_res = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "09:30:00",
            },
            headers=pat_a_headers,
        )
    assert book_res.status_code == 201
    appt_id = book_res.json()["id"]

    # Clinic cancels appointment -> creates in-app patient notification
    with patch(
        "app.routes.admin.email_service.send_appointment_cancellation_email",
        return_value=(True, None),
    ) as mock_cancel_email:
        cancel_res = client.post(f"/admin/appointments/{appt_id}/cancel", headers=admin_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"
    assert mock_cancel_email.call_count == 1

    notifs = client.get("/notifications", headers=pat_a_headers).json()
    cancel_notifs = [
        n for n in notifs if n["related_appointment_id"] == appt_id and n["title"] == "Appointment Cancelled"
    ]
    assert len(cancel_notifs) == 1
    assert cancel_notifs[0]["is_read"] is False

    # Duplicate cancel does not create duplicate notification
    with patch(
        "app.routes.admin.email_service.send_appointment_cancellation_email",
        return_value=(True, None),
    ):
        dup_cancel = client.post(f"/admin/appointments/{appt_id}/cancel", headers=admin_headers)
    assert dup_cancel.status_code == 200
    notifs_after_dup = client.get("/notifications", headers=pat_a_headers).json()
    assert (
        len([n for n in notifs_after_dup if n["related_appointment_id"] == appt_id and n["title"] == "Appointment Cancelled"])
        == 1
    )

    # Notification error must NOT fail clinic cancellation or email sending
    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        book2_res = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "10:00:00",
            },
            headers=pat_a_headers,
        )
    assert book2_res.status_code == 201
    appt2_id = book2_res.json()["id"]

    with (
        patch(
            "app.routes.admin.notification_service.notify_appointment_cancelled",
            side_effect=RuntimeError("simulated notification failure"),
        ),
        patch(
            "app.routes.admin.email_service.send_appointment_cancellation_email",
            return_value=(True, None),
        ) as mock_cancel_email2,
    ):
        cancel2_res = client.post(f"/admin/appointments/{appt2_id}/cancel", headers=admin_headers)
    assert cancel2_res.status_code == 200
    assert cancel2_res.json()["status"] == "cancelled"
    assert mock_cancel_email2.call_count == 1
