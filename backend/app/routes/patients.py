from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.database import get_db
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.patient import PatientProfileResponse, PatientProfileUpdate

router = APIRouter(prefix="/patients", tags=["Patients"])


def _get_or_create_profile(user: User, db: Session) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        profile = PatientProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/me", response_model=dict)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user info and profile."""
    profile = _get_or_create_profile(current_user, db)
    return {
        "id": current_user.id,
        "mobile_number": current_user.mobile_number,
        "country_code": current_user.country_code,
        "role": current_user.role,
        "is_verified": current_user.is_verified,
        "profile": PatientProfileResponse.model_validate(profile),
    }


@router.get("/profile", response_model=PatientProfileResponse)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get patient profile."""
    profile = _get_or_create_profile(current_user, db)
    return profile


@router.put("/profile", response_model=PatientProfileResponse)
def update_profile(
    update_data: PatientProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update patient profile."""
    profile = _get_or_create_profile(current_user, db)
    for field, value in update_data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
