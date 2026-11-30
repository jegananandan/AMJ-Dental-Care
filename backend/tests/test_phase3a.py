from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

from app.core.security import create_access_token
from app.models.appointment import Appointment
from app.models.patient import PatientProfile
from app.models.service import DentalService
from app.models.user import User
from tests.conftest import TestingSessionLocal


def _seed_admin_and_patient():
    suffix = uuid4().hex[:8]
    db = TestingSessionLocal()
    try:
        admin_user = User(
            id=f"p3a-admin-{suffix}",
            mobile_number=f"99{uuid4().int % 100000000:08d}",
            country_code="+91",
            role="admin",
            is_verified=True,
        )
        patient_user = User(
            id=f"p3a-patient-{suffix}",
            mobile_number=f"98{uuid4().int % 100000000:08d}",
            country_code="+91",
            email=f"patient.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        db.add_all([admin_user, patient_user])
        db.flush()

        profile = PatientProfile(
            id=f"p3a-profile-{suffix}",
            user_id=patient_user.id,
            full_name="Phase3A Patient",
            email=f"patient.{suffix}@example.com",
        )
        service = DentalService(
            id=f"p3a-service-{suffix}",
            name="Dental Checkup",
            estimated_duration_minutes=30,
            is_available=True,
        )
        db.add_all([profile, service])
        db.commit()

        admin_token = create_access_token({"sub": admin_user.id, "role": "admin"})
        patient_token = create_access_token({"sub": patient_user.id, "role": "patient"})
        return (
            {"Authorization": f"Bearer {admin_token}"},
            {"Authorization": f"Bearer {patient_token}"},
            profile.id,
            service.id,
        )
    finally:
        db.close()


def test_admin_email_status_sanitization_and_resend(client):
    a_headers, p_headers, _, service_id = _seed_admin_and_patient()
    appt_date = (date.today() + timedelta(days=5)).isoformat()

    # Create pending appointment where initial email fails
    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(False, "Email service timed out. Please try again."),
    ):
        res = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "09:30:00",
            },
            headers=p_headers,
        )
    assert res.status_code == 201
    appt_id = res.json()["id"]

    # Admin list & detail endpoints expose email_status and sanitized email_error
    list_res = client.get("/admin/appointments", headers=a_headers)
    assert list_res.status_code == 200
    row = next(item for item in list_res.json()["items"] if item["id"] == appt_id)
    assert row["email_status"] == "failed"
    assert row["email_error"] == "Email service timed out. Please try again."

    # Force an unsanitized internal error in DB and verify serializer masks it
    db = TestingSessionLocal()
    try:
        appt_obj = db.query(Appointment).filter(Appointment.id == appt_id).first()
        appt_obj.email_error = "Internal secret key xkeysib-12345 failed"
        db.commit()
    finally:
        db.close()

    detail_res = client.get(f"/admin/appointments/{appt_id}", headers=a_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["email_error"] == "Email delivery failed. Please try again."
    assert "xkeysib" not in detail_res.json()["email_error"]

    # Resend works for pending appointment
    with patch(
        "app.routes.admin.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        resend_res = client.post(
            f"/admin/appointments/{appt_id}/resend-confirmation-email",
            headers=a_headers,
        )
    assert resend_res.status_code == 200
    assert resend_res.json()["success"] is True
    assert resend_res.json()["email_status"] == "sent"

    # Approve and verify resend still works for approved appointment
    with patch(
        "app.routes.admin.email_service.send_appointment_approval_email",
        return_value=(True, None),
    ):
        approve_res = client.post(f"/admin/appointments/{appt_id}/approve", headers=a_headers)
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"

    with patch(
        "app.routes.admin.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        resend_approved = client.post(
            f"/admin/appointments/{appt_id}/resend-confirmation-email",
            headers=a_headers,
        )
    assert resend_approved.status_code == 200
    assert resend_approved.json()["email_status"] == "sent"


def test_resend_rejected_for_non_confirmation_statuses(client):
    a_headers, p_headers, _, service_id = _seed_admin_and_patient()
    appt_date = (date.today() + timedelta(days=6)).isoformat()

    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        res = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "10:00:00",
            },
            headers=p_headers,
        )
    appt_id = res.json()["id"]

    with patch(
        "app.routes.admin.email_service.send_appointment_reschedule_email",
        return_value=(True, None),
    ):
        resched = client.post(
            f"/admin/appointments/{appt_id}/reschedule",
            json={"new_date": appt_date, "new_time": "10:30:00"},
            headers=a_headers,
        )
    assert resched.status_code == 200

    resend_resched = client.post(
        f"/admin/appointments/{appt_id}/resend-confirmation-email",
        headers=a_headers,
    )
    assert resend_resched.status_code == 400
    assert "only supported for pending or approved" in resend_resched.json()["detail"]


def test_invalid_appointment_status_transitions(client):
    a_headers, p_headers, _, service_id = _seed_admin_and_patient()
    appt_date = (date.today() + timedelta(days=7)).isoformat()

    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        res = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "11:00:00",
            },
            headers=p_headers,
        )
    appt_id = res.json()["id"]

    # Cannot mark pending appointment as completed or no-show
    assert client.post(f"/admin/appointments/{appt_id}/complete", headers=a_headers).status_code == 400
    assert client.post(f"/admin/appointments/{appt_id}/no-show", headers=a_headers).status_code == 400

    # Approve -> Complete
    with patch("app.routes.admin.email_service.send_appointment_approval_email", return_value=(True, None)):
        assert client.post(f"/admin/appointments/{appt_id}/approve", headers=a_headers).status_code == 200
    assert client.post(f"/admin/appointments/{appt_id}/complete", headers=a_headers).status_code == 200

    # Completed appointment cannot be rescheduled, cancelled, or marked no-show
    resched_completed = client.post(
        f"/admin/appointments/{appt_id}/reschedule",
        json={"new_date": appt_date, "new_time": "11:30:00"},
        headers=a_headers,
    )
    assert resched_completed.status_code == 400
    assert client.post(f"/admin/appointments/{appt_id}/cancel", headers=a_headers).status_code == 400
    assert client.post(f"/admin/appointments/{appt_id}/no-show", headers=a_headers).status_code == 400

    # Second booking -> Reject -> cannot reschedule or cancel
    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        res2 = client.post(
            "/appointments",
            json={
                "service_id": service_id,
                "appointment_date": appt_date,
                "appointment_time": "11:30:00",
            },
            headers=p_headers,
        )
    appt2_id = res2.json()["id"]
    with patch("app.routes.admin.email_service.send_appointment_rejection_email", return_value=(True, None)):
        assert client.post(f"/admin/appointments/{appt2_id}/reject", json={"reason": "Full"}, headers=a_headers).status_code == 200

    assert (
        client.post(
            f"/admin/appointments/{appt2_id}/reschedule",
            json={"new_date": appt_date, "new_time": "12:00:00"},
            headers=a_headers,
        ).status_code
        == 400
    )
    assert client.post(f"/admin/appointments/{appt2_id}/cancel", headers=a_headers).status_code == 400
