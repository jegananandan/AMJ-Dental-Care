from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.config import settings
from app.core.security import create_access_token, decode_token, hash_password
from app.models.admin import Admin
from app.models.user import User
from tests.conftest import TestingSessionLocal


def test_admin_access_token_lifetime_default_and_patient_preserved(client):
    assert settings.ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES == 30
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60 * 24

    res = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert res.status_code == 200
    payload = decode_token(res.json()["access_token"])
    assert "tv" in payload
    exp_dt = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    remaining = exp_dt - datetime.now(timezone.utc)
    assert timedelta(minutes=25) <= remaining <= timedelta(minutes=31)


def test_expired_admin_token_rejected(client):
    db = TestingSessionLocal()
    try:
        adm = db.query(Admin).filter(Admin.email == settings.ADMIN_EMAIL).first()
        expired = create_access_token(
            {"sub": adm.user_id, "role": "admin", "tv": adm.token_version},
            expires_delta=timedelta(seconds=-10),
        )
    finally:
        db.close()

    assert (
        client.get("/admin/stats", headers={"Authorization": f"Bearer {expired}"}).status_code
        == 401
    )
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": expired})
        with pytest.raises(WebSocketDisconnect) as exc_info:
            ws.receive_json()
        assert exc_info.value.code == 1008


def test_logout_revokes_admin_tokens_across_api_refresh_and_ws(client):
    login_res = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert login_res.status_code == 200
    t1 = login_res.json()["access_token"]
    r1 = login_res.json()["refresh_token"]
    headers1 = {"Authorization": f"Bearer {t1}"}

    # Valid before logout
    assert client.get("/admin/stats", headers=headers1).status_code == 200
    assert client.get("/auth/admin/me", headers=headers1).status_code == 200
    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": t1})
        assert ws.receive_json() == {"type": "auth_ok"}

    # Logout revokes token_version server-side
    logout_res = client.post("/auth/logout", headers=headers1)
    assert logout_res.status_code == 200

    # Revoked access & refresh tokens rejected
    assert client.get("/admin/stats", headers=headers1).status_code == 401
    assert client.get("/auth/admin/me", headers=headers1).status_code == 401
    assert client.post("/auth/logout", headers=headers1).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": r1}).status_code == 401

    with client.websocket_connect("/ws/admin") as ws:
        ws.send_json({"type": "auth", "token": t1})
        with pytest.raises(WebSocketDisconnect) as exc_info:
            ws.receive_json()
        assert exc_info.value.code == 1008

    # Fresh login issues new token_version that works while old token stays rejected
    relogin = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert relogin.status_code == 200
    t2 = relogin.json()["access_token"]
    assert client.get("/admin/stats", headers={"Authorization": f"Bearer {t2}"}).status_code == 200
    assert client.get("/admin/stats", headers=headers1).status_code == 401


def test_admin_logout_does_not_revoke_other_admin_or_patient_tokens(client):
    suffix = uuid4().hex[:8]
    other_email = f"admin2.{suffix}@amjdentalcare.com"
    other_pw = "OtherAdmin!2026"

    db = TestingSessionLocal()
    try:
        u2 = User(
            id=f"u2-{suffix}",
            mobile_number=f"91{uuid4().int % 100000000:08d}",
            country_code="+91",
            role="admin",
            is_verified=True,
        )
        pat = User(
            id=f"pat-{suffix}",
            mobile_number=f"92{uuid4().int % 100000000:08d}",
            country_code="+91",
            role="patient",
            is_verified=True,
        )
        db.add_all([u2, pat])
        db.flush()
        db.add(
            Admin(
                user_id=u2.id,
                full_name="Second Admin",
                email=other_email,
                password_hash=hash_password(other_pw),
                is_super_admin=False,
            )
        )
        db.commit()
        pat_token = create_access_token({"sub": pat.id, "role": "patient"})
    finally:
        db.close()

    adm1 = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    adm2 = client.post(
        "/auth/admin/login",
        json={"email": other_email, "password": other_pw},
    )
    assert adm1.status_code == 200 and adm2.status_code == 200

    # Logout Admin 1
    assert (
        client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {adm1.json()['access_token']}"},
        ).status_code
        == 200
    )

    # Admin 2 and Patient tokens remain valid
    assert (
        client.get(
            "/admin/stats",
            headers={"Authorization": f"Bearer {adm2.json()['access_token']}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/patients/me",
            headers={"Authorization": f"Bearer {pat_token}"},
        ).status_code
        == 200
    )
