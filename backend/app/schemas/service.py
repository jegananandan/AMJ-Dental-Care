from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class ServiceResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    estimated_duration_minutes: int
    price: Optional[Decimal] = None
    is_available: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ServiceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    estimated_duration_minutes: int = 30
    price: Optional[Decimal] = None


class ServiceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    estimated_duration_minutes: Optional[int] = None
    price: Optional[Decimal] = None
    is_available: Optional[bool] = None
