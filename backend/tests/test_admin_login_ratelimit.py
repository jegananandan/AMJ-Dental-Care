from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.models.admin import AdminLoginAttempt
from tests.conftest import TestingSessionLocal


def _clear_attempts(*keys: str):
    db = TestingSessionLocal()
    try:
        if keys:
            db.query(AdminLoginAttempt).filter(AdminLoginAttempt.key.in_(keys)).delete(
                synchronize_session=False
            )
        else:
            db.query(AdminLoginAttempt).delete()
        db.commit()
    finally:
        db.close()


def test_repeated_failed_logins_trigger_cooldown_and_generic_errors(client):
    _clear_attempts()
    ip_headers = {"X-Forwarded-For": "203.0.113.10"}

    # Wrong password for existing admin and non-existent email return identical generic 401
    r_existing = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": "WrongPassword1"},
        headers=ip_headers,
    )
    assert r_existing.status_code == 401
    assert r_existing.json()["detail"] == "Invalid email or password"

    for idx in range(settings.ADMIN_LOGIN_MAX_ATTEMPTS - 1):
        res = client.post(
            "/auth/admin/login",
            json={"email": settings.ADMIN_EMAIL, "password": f"WrongPass{idx}"},
            headers=ip_headers,
        )
        assert res.status_code == 401
        assert res.json()["detail"] == "Invalid email or password"

    # Next attempt is blocked with 429 even with correct password
    blocked = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        headers=ip_headers,
    )
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Too many failed login attempts. Please try again later."
    _clear_attempts()


def test_cannot_bypass_ip_limit_by_switching_emails(client):
    _clear_attempts()
    ip_headers = {"X-Forwarded-For": "203.0.113.20"}

    for idx in range(settings.ADMIN_LOGIN_MAX_ATTEMPTS):
        res = client.post(
            "/auth/admin/login",
            json={"email": f"attacker{idx}@example.com", "password": "BadPassword!"},
            headers=ip_headers,
        )
        assert res.status_code == 401
        assert res.json()["detail"] == "Invalid email or password"

    # Trying the real admin email from the same IP is also blocked
    blocked = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        headers=ip_headers,
    )
    assert blocked.status_code == 429
    _clear_attempts()


def test_cannot_bypass_account_limit_by_rotating_ips(client):
    _clear_attempts()
    target_email = settings.ADMIN_EMAIL

    for idx in range(settings.ADMIN_LOGIN_MAX_ATTEMPTS):
        res = client.post(
            "/auth/admin/login",
            json={"email": target_email, "password": "WrongPassword!"},
            headers={"X-Forwarded-For": f"198.51.100.{idx + 1}"},
        )
        assert res.status_code == 401

    # Fresh IP targeting the same admin account is still blocked
    blocked = client.post(
        "/auth/admin/login",
        json={"email": target_email, "password": settings.ADMIN_PASSWORD},
        headers={"X-Forwarded-For": "198.51.100.250"},
    )
    assert blocked.status_code == 429
    _clear_attempts()


def test_cooldown_expiry_and_successful_login_clears_failures(client):
    _clear_attempts()
    ip_headers = {"X-Forwarded-For": "203.0.113.30"}

    # Trigger lockout
    for _ in range(settings.ADMIN_LOGIN_MAX_ATTEMPTS):
        client.post(
            "/auth/admin/login",
            json={"email": settings.ADMIN_EMAIL, "password": "WrongPassword!"},
            headers=ip_headers,
        )
    assert (
        client.post(
            "/auth/admin/login",
            json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
            headers=ip_headers,
        ).status_code
        == 429
    )

    # Simulate cooldown expiry
    db = TestingSessionLocal()
    try:
        db.query(AdminLoginAttempt).update(
            {"locked_until": datetime.now(timezone.utc) - timedelta(seconds=5)}
        )
        db.commit()
    finally:
        db.close()

    # Successful login now succeeds and clears failure tracking
    ok = client.post(
        "/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        headers=ip_headers,
    )
    assert ok.status_code == 200
    assert "access_token" in ok.json()

    db = TestingSessionLocal()
    try:
        remaining = (
            db.query(AdminLoginAttempt)
            .filter(
                AdminLoginAttempt.key.in_(
                    [f"ip:203.0.113.30", f"acct:{settings.ADMIN_EMAIL.lower()}"]
                )
            )
            .count()
        )
        assert remaining == 0
    finally:
        db.close()
    _clear_attempts()
