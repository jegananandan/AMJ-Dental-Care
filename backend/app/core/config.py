from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./amjdental.db"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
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

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://localhost:8081,http://127.0.0.1:5173"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
