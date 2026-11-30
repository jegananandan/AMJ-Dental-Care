import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _valid_prod_kwargs():
    return {
        "_env_file": None,
        "DEV_MODE": False,
        "SECRET_KEY": "prod-strong-random-signing-key-32-plus-chars",
        "ADMIN_PASSWORD": "StrongProdAdminPassword!2026",
        "CORS_ORIGINS": "https://admin.amjdental.example",
    }


def test_local_dev_configuration_remains_valid():
    cfg = Settings(_env_file=None, DEV_MODE=True)
    assert cfg.DEV_MODE is True
    assert len(cfg.cors_origins_list) > 0


def test_production_rejects_placeholder_or_short_secret_key():
    for bad_secret in ("", "dev-secret-key-change-in-production", "changeme", "too-short"):
        kwargs = _valid_prod_kwargs()
        kwargs["SECRET_KEY"] = bad_secret
        with pytest.raises(ValidationError, match="SECRET_KEY"):
            Settings(**kwargs)


def test_production_rejects_default_or_empty_admin_password():
    for bad_pw in ("", "AMJAdmin@2026", "admin", "password"):
        kwargs = _valid_prod_kwargs()
        kwargs["ADMIN_PASSWORD"] = bad_pw
        with pytest.raises(ValidationError, match="ADMIN_PASSWORD"):
            Settings(**kwargs)


def test_production_rejects_empty_or_wildcard_cors_origins():
    for bad_cors in ("", "   ", "*", "https://admin.amjdental.example,*"):
        kwargs = _valid_prod_kwargs()
        kwargs["CORS_ORIGINS"] = bad_cors
        with pytest.raises(ValidationError, match="CORS_ORIGINS"):
            Settings(**kwargs)


def test_production_accepts_explicit_valid_settings():
    cfg = Settings(**_valid_prod_kwargs())
    assert cfg.DEV_MODE is False
    assert cfg.cors_origins_list == ["https://admin.amjdental.example"]


def test_cors_middleware_allows_local_dev_without_wildcard(client):
    res = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3003",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3003"
    assert res.headers.get("access-control-allow-origin") != "*"
