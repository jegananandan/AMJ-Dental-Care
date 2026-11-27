import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import generate_otp, hash_otp, verify_otp
from app.models.patient import PatientProfile
from app.models.user import OTPVerification, User

logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AuthService:
    def get_or_create_user(self, db: Session, mobile_number: str, country_code: str = "+91"):
        """Get existing user by mobile number or create a new one."""
        user = (
            db.query(User)
            .filter(User.mobile_number == mobile_number, User.country_code == country_code)
            .first()
        )
        is_new = False
        if not user:
            user = User(mobile_number=mobile_number, country_code=country_code)
            db.add(user)
            db.commit()
            db.refresh(user)
            is_new = True
        return user, is_new

    def get_or_create_user_by_email(self, db: Session, email: str):
        """Get existing user by email (or linked PatientProfile.email) or create a new one."""
        normalized = email.strip().lower()
        user = db.query(User).filter(User.email == normalized).first()
        if user:
            return user, False

        # Preserve existing patient records & appointments if email already exists in PatientProfile
        profile = db.query(PatientProfile).filter(PatientProfile.email == normalized).first()
        if profile and profile.user:
            profile.user.email = normalized
            db.commit()
            db.refresh(profile.user)
            return profile.user, False

        user = User(email=normalized, mobile_number="", country_code="+91")
        db.add(user)
        db.flush()
        db.add(PatientProfile(user_id=user.id, email=normalized))
        db.commit()
        db.refresh(user)
        return user, True

    def check_resend_cooldown(self, db: Session, user_id: str) -> int:
        """Return remaining cooldown seconds if an OTP was requested too recently, else 0."""
        latest = (
            db.query(OTPVerification)
            .filter(OTPVerification.user_id == user_id)
            .order_by(OTPVerification.created_at.desc())
            .first()
        )
        if not latest or not latest.created_at:
            return 0
        elapsed = (datetime.now(timezone.utc) - _as_utc(latest.created_at)).total_seconds()
        remaining = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed)
        return max(0, remaining)

    def check_rate_limit(self, db: Session, user_id: str) -> bool:
        """Check if OTP rate limit is exceeded. Returns True if allowed."""
        window_start = datetime.now(timezone.utc) - timedelta(
            minutes=settings.OTP_RATE_LIMIT_WINDOW_MINUTES
        )
        count = (
            db.query(OTPVerification)
            .filter(
                OTPVerification.user_id == user_id,
                OTPVerification.created_at >= window_start,
            )
            .count()
        )
        return count < settings.OTP_RATE_LIMIT_MAX

    def create_otp(self, db: Session, user_id: str) -> tuple[str, OTPVerification]:
        """Generate and store hashed OTP for user. Returns (plain_otp, otp_record)."""
        db.query(OTPVerification).filter(
            OTPVerification.user_id == user_id,
            OTPVerification.is_used == False,
        ).update({"is_used": True})

        otp = generate_otp()
        otp_hash = hash_otp(otp)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

        otp_record = OTPVerification(
            user_id=user_id,
            otp_hash=otp_hash,
            expires_at=expires_at,
        )
        db.add(otp_record)
        db.commit()
        db.refresh(otp_record)
        return otp, otp_record

    def verify_otp(self, db: Session, user_id: str, otp: str) -> tuple[bool, str]:
        """Verify OTP. Returns (success, error_message)."""
        now = datetime.now(timezone.utc)
        otp_record = (
            db.query(OTPVerification)
            .filter(
                OTPVerification.user_id == user_id,
                OTPVerification.is_used == False,
            )
            .order_by(OTPVerification.created_at.desc())
            .first()
        )

        if not otp_record or _as_utc(otp_record.expires_at) <= now:
            return False, "Your OTP has expired. Please request a new OTP."

        otp_record.attempt_count += 1

        if otp_record.attempt_count > settings.OTP_MAX_ATTEMPTS:
            otp_record.is_used = True
            db.commit()
            return False, "Too many attempts. Please request a new OTP."

        if not verify_otp(otp, otp_record.otp_hash):
            db.commit()
            return False, f"Incorrect OTP. {settings.OTP_MAX_ATTEMPTS - otp_record.attempt_count} attempts remaining."

        otp_record.is_used = True
        db.commit()
        return True, ""


auth_service = AuthService()
