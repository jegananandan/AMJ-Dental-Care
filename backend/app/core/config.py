from typing import Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings

_PLACEHOLDER_SECRETS = {
    "",
    "dev-secret-key-change-in-production",
    "changeme",
    "secret",
    "replace-me",
    "your-secret-key",
}

_PLACEHOLDER_ADMIN_PASSWORDS = {
    "",
    "amjadmin@2026",
    "admin",
    "password",
    "changeme",
    "123456",
}


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./amjdental.db"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # WhatsApp
    WHATSAPP_API_URL: str = "https://graph.facebook.com/v18.0"
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_ADMIN_NUMBER: str = ""

    # WhatsApp Template IDs
    WHATSAPP_TEMPLATE_OTP: str = "amj_otp"
    WHATSAPP_TEMPLATE_APPROVAL: str = "amj_appointment_approved"
    WHATSAPP_TEMPLATE_REJECTION: str = "amj_appointment_rejected"
    WHATSAPP_TEMPLATE_RESCHEDULE: str = "amj_appointment_rescheduled"

    # Dev mode
    DEV_MODE: bool = True

    # App
    APP_NAME: str = "AMJ Dental Care"
    TIMEZONE: str = "Asia/Kolkata"

    # OTP
    OTP_EXPIRE_MINUTES: int = 10
    OTP_MAX_ATTEMPTS: int = 3
    OTP_RATE_LIMIT_WINDOW_MINUTES: int = 60
    OTP_RATE_LIMIT_MAX: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60

    # Email / Gmail SMTP & Brevo API
    BREVO_API_KEY: str = ""
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""

    # PDF
    PDF_OUTPUT_DIR: str = "pdfs"

    # Admin
    ADMIN_MOBILE: str = "919000000000"
    ADMIN_NAME: str = "AMJ Admin"
    ADMIN_EMAIL: str = "admin@amjdentalcare.com"
    ADMIN_PASSWORD: str = "AMJAdmin@2026"
    ADMIN_LOGIN_MAX_ATTEMPTS: int = 5
    ADMIN_LOGIN_WINDOW_MINUTES: int = 15
    ADMIN_LOGIN_LOCKOUT_MINUTES: int = 15
    ADMIN_LOGIN_MAX_TRACKED_KEYS: int = 10000

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://localhost:8081,http://127.0.0.1:5173"

    model_config = {"env_file": ".env", "extra": "ignore"}

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.DEV_MODE:
            return self

        secret = (self.SECRET_KEY or "").strip()
        if secret.lower() in _PLACEHOLDER_SECRETS or len(secret) < 32:
            raise ValueError(
                "Production configuration error: SECRET_KEY must be set to a strong "
                "non-default value (at least 32 characters) when DEV_MODE=False."
            )

        admin_pw = (self.ADMIN_PASSWORD or "").strip()
        if admin_pw.lower() in _PLACEHOLDER_ADMIN_PASSWORDS:
            raise ValueError(
                "Production configuration error: ADMIN_PASSWORD must be explicitly set "
                "to a non-default password when DEV_MODE=False."
            )

        origins = self.cors_origins_list
        if not origins or any(o == "*" for o in origins):
            raise ValueError(
                "Production configuration error: CORS_ORIGINS must specify explicit "
                "origins and cannot be empty or '*' when DEV_MODE=False."
            )

        return self


settings = Settings()
