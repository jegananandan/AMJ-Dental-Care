from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.settings import ClinicSettings

router = APIRouter(prefix="/settings", tags=["Settings"])


class ClinicSettingsOut(BaseModel):
    id: Optional[str] = None
    clinic_name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    email: Optional[str] = None
    google_maps_url: Optional[str] = None
    maps_url: Optional[str] = None
    emergency_contact: Optional[str] = None
    timezone: str = "Asia/Kolkata"

    model_config = {"from_attributes": True}


@router.get("/clinic", response_model=ClinicSettingsOut)
def get_clinic_settings(db: Session = Depends(get_db)):
    """Get public clinic contact & location settings."""
    settings_row = db.query(ClinicSettings).first()
    if not settings_row:
        return ClinicSettingsOut(clinic_name="AMJ Dental Care")
    out = ClinicSettingsOut.model_validate(settings_row)
    out.maps_url = settings_row.google_maps_url
    return out
