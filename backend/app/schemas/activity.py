from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


class ActivityCreate(BaseModel):
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    activity_date: Optional[date] = None
    is_published: bool = False


class ActivityResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    activity_date: Optional[date] = None
    is_published: bool
    created_at: datetime

    model_config = {"from_attributes": True}
