from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class SpecialistResponse(BaseModel):
    id: str
    full_name: str
    specialty: str
    experience_years: int
    description: Optional[str] = None
    photo_url: Optional[str] = None
    is_available: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SpecialistCreate(BaseModel):
    full_name: str
    specialty: str
    experience_years: int = 0
    description: Optional[str] = None
    photo_url: Optional[str] = None


class SpecialistUpdate(BaseModel):
    full_name: Optional[str] = None
    specialty: Optional[str] = None
    experience_years: Optional[int] = None
    description: Optional[str] = None
    photo_url: Optional[str] = None
    is_available: Optional[bool] = None
