from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    profile_image_url: Optional[str] = None


class PatientProfileResponse(BaseModel):
    id: str
    user_id: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    profile_image_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class PatientListItem(BaseModel):
    id: str
    mobile_number: str
    country_code: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
