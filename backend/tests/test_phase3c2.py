from datetime import date, timedelta
from unittest.mock import patch
from uuid import uuid4

from app.core.security import create_access_token
from app.models.patient import PatientProfile
from app.models.service import DentalService
from app.models.user import User
from tests.conftest import TestingSessionLocal


def _seed_patients_and_appointment():
    suffix = uuid4().hex[:8]
    db = TestingSessionLocal()
    try:
        admin = User(
            id=f"p3c2-admin-{suffix}",
            mobile_number=f"94{uuid4().int % 100000000:08d}",
            country_code="+91",
            role="admin",
            is_verified=True,
        )
        p1 = User(
            id=f"p3c2-p1-{suffix}",
            mobile_number="9111100001",
            country_code="+91",
            email=f"alpha.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        p2 = User(
            id=f"p3c2-p2-{suffix}",
            mobile_number="9222200002",
            country_code="+91",
            email=f"beta.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        p3 = User(
            id=f"p3c2-p3-{suffix}",
            mobile_number="9333300003",
            country_code="+91",
            email=f"gamma.{suffix}@example.com",
            role="patient",
            is_verified=True,
        )
        db.add_all([admin, p1, p2, p3])
        db.flush()

        prof1 = PatientProfile(
            id=f"p3c2-prof1-{suffix}",
            user_id=p1.id,
            full_name=f"Alpha Patient {suffix}",
            email=p1.email,
            dob=date(1995, 4, 10),
            gender="female",
            address="123 Private Street, Chennai",
        )
        prof2 = PatientProfile(
            id=f"p3c2-prof2-{suffix}",
            user_id=p2.id,
            full_name=f"Beta Patient {suffix}",
            email=p2.email,
            dob=date(1992, 8, 20),
            gender="male",
            address="456 Hidden Ave",
        )
        prof3 = PatientProfile(
            id=f"p3c2-prof3-{suffix}",
            user_id=p3.id,
            full_name=f"Gamma Patient {suffix}",
            email=p3.email,
        )
        svc = DentalService(
            id=f"p3c2-svc-{suffix}",
            name="Consultation",
            estimated_duration_minutes=30,
            is_available=True,
        )
        db.add_all([prof1, prof2, prof3, svc])
        db.commit()

        return (
            suffix,
            {"Authorization": f"Bearer {create_access_token({'sub': admin.id, 'role': 'admin'})}"},
            {"Authorization": f"Bearer {create_access_token({'sub': p1.id, 'role': 'patient'})}"},
            prof1.id,
            svc.id,
        )
    finally:
        db.close()


def test_admin_patients_pagination_search_and_pii_minimization(client):
    suffix, a_headers, p1_headers, prof1_id, _ = _seed_patients_and_appointment()

    # Patient role still blocked
    assert client.get("/admin/patients", headers=p1_headers).status_code == 403

    # Search by name, mobile, and email
    by_name = client.get(f"/admin/patients?search=Alpha%20Patient%20{suffix}", headers=a_headers)
    assert by_name.status_code == 200
    assert by_name.json()["total"] == 1
    row = by_name.json()["items"][0]
    assert row["email"] == f"alpha.{suffix}@example.com"
    # List response minimizes PII (no dob or address)
    assert "dob" not in row
    assert "address" not in row

    by_mobile = client.get("/admin/patients?search=9222200002", headers=a_headers)
    assert by_mobile.status_code == 200
    assert any(i["mobile_number"].endswith("9222200002") for i in by_mobile.json()["items"])

    by_email = client.get(f"/admin/patients?search=gamma.{suffix}@example.com", headers=a_headers)
    assert by_email.status_code == 200
    assert by_email.json()["total"] == 1

    # Server-side pagination
    p1_res = client.get(f"/admin/patients?search={suffix}&page=1&size=2", headers=a_headers)
    p2_res = client.get(f"/admin/patients?search={suffix}&page=2&size=2", headers=a_headers)
    assert p1_res.status_code == 200 and p2_res.status_code == 200
    assert p1_res.json()["total"] == 3
    assert p1_res.json()["pages"] == 2
    assert len(p1_res.json()["items"]) == 2
    assert len(p2_res.json()["items"]) == 1

    # Detail endpoint preserves full PII
    detail_res = client.get(f"/admin/patients/{prof1_id}", headers=a_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["dob"] == "1995-04-10"
    assert detail_res.json()["address"] == "123 Private Street, Chennai"


def test_admin_appointments_list_vs_detail_pii_minimization(client):
    _, a_headers, p1_headers, _, svc_id = _seed_patients_and_appointment()
    appt_date = (date.today() + timedelta(days=9)).isoformat()

    with patch(
        "app.routes.appointments.email_service.send_appointment_confirmation_email",
        return_value=(True, None),
    ):
        res = client.post(
            "/appointments",
            json={
                "service_id": svc_id,
                "appointment_date": appt_date,
                "appointment_time": "10:00:00",
            },
            headers=p1_headers,
        )
    assert res.status_code == 201
    appt_id = res.json()["id"]

    # List and stats endpoints omit sensitive PII fields
    list_res = client.get("/admin/appointments", headers=a_headers)
    assert list_res.status_code == 200
    row = next(item for item in list_res.json()["items"] if item["id"] == appt_id)
    assert "dob" not in row["patient"]
    assert "address" not in row["patient"]

    stats_res = client.get("/admin/stats", headers=a_headers)
    assert stats_res.status_code == 200
    recent = next(item for item in stats_res.json()["recent_appointments"] if item["id"] == appt_id)
    assert "dob" not in recent["patient"]
    assert "address" not in recent["patient"]

    # Single appointment detail endpoint preserves full patient PII
    detail_res = client.get(f"/admin/appointments/{appt_id}", headers=a_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["patient"]["dob"] == "1995-04-10"
    assert detail_res.json()["patient"]["address"] == "123 Private Street, Chennai"
