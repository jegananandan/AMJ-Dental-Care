from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, status
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_admin, get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.database.database import get_db
from app.models.admin import Admin
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.auth import (
    AdminLoginRequest,
    AdminLoginResponse,
    AdminProfileOut,
    LogoutRequest,
    RefreshTokenRequest,
    SendOTPRequest,
    SendOTPResponse,
    TokenResponse,
    VerifyOTPRequest,
)
from app.services.auth_service import auth_service
from app.services.email_service import email_service
from app.services.whatsapp_service import whatsapp_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/send-otp", response_model=SendOTPResponse)
def send_otp(request: SendOTPRequest, db: Session = Depends(get_db)):
    """Send OTP to email (Gmail SMTP) or mobile number for authentication."""
    if request.email:
        user, _ = auth_service.get_or_create_user_by_email(db, str(request.email))
    else:
        user, _ = auth_service.get_or_create_user(
            db, request.mobile_number, request.country_code
        )

    cooldown_remaining = auth_service.check_resend_cooldown(db, user.id)
    if cooldown_remaining > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Please wait {cooldown_remaining} seconds before requesting a new OTP.",
        )

    if not auth_service.check_rate_limit(db, user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many OTP requests. Please wait {settings.OTP_RATE_LIMIT_WINDOW_MINUTES} minutes.",
        )

    otp, _ = auth_service.create_otp(db, user.id)

    if request.email:
        sent, err_msg = email_service.send_otp_email(str(request.email).strip().lower(), otp)
        if not sent:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=err_msg or "Failed to send OTP email.",
            )
    else:
        full_number = f"{request.country_code.replace('+', '')}{request.mobile_number}"
        whatsapp_service.send_otp(full_number, otp)

    response = SendOTPResponse(
        message="OTP sent successfully",
        user_id=user.id,
        expires_in_seconds=settings.OTP_EXPIRE_MINUTES * 60,
    )

    return response


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(request: VerifyOTPRequest, db: Session = Depends(get_db)):
    """Verify OTP and return JWT tokens."""
    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    is_new_user = not user.is_verified
    success, error_msg = auth_service.verify_otp(db, request.user_id, request.otp)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)

    user.is_verified = True
    user.last_login = datetime.now(timezone.utc)
    if user.email:
        profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        if profile and not profile.email:
            profile.email = user.email
    db.commit()

    token_data = {"sub": user.id, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        is_new_user=is_new_user,
    )


@router.post("/admin/login", response_model=AdminLoginResponse)
def admin_login(request: AdminLoginRequest, db: Session = Depends(get_db)):
    """Secure email + password login for clinic administrators."""
    admin = db.query(Admin).filter(Admin.email == request.email).first()
    if not admin or not admin.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not verify_password(request.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    user = db.query(User).filter(User.id == admin.user_id).first()
    if not user or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    token_data = {"sub": user.id, "role": "admin"}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return AdminLoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        admin=AdminProfileOut(
            id=admin.id,
            user_id=admin.user_id,
            full_name=admin.full_name,
            email=admin.email,
            is_super_admin=admin.is_super_admin,
            mobile_number=user.mobile_number,
        ),
    )


@router.get("/admin/me", response_model=AdminProfileOut)
def get_admin_me(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get current authenticated administrator profile."""
    admin = db.query(Admin).filter(Admin.user_id == current_admin.id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Admin profile not found")
    return AdminProfileOut(
        id=admin.id,
        user_id=admin.user_id,
        full_name=admin.full_name,
        email=admin.email,
        is_super_admin=admin.is_super_admin,
        mobile_number=current_admin.mobile_number,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Refresh access token using refresh token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid refresh token",
    )
    try:
        payload = decode_token(request.refresh_token)
        if payload.get("type") != "refresh":
            raise credentials_exception
        user_id: str = payload.get("sub")
        if not user_id:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise credentials_exception

    token_data = {"sub": user.id, "role": user.role}
    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)


@router.post("/logout")
def logout(
    request: Optional[LogoutRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
):
    """Logout user (client discards tokens)."""
    return {"message": "Logged out successfully"}
