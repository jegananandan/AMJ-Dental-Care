from datetime import date, time
from typing import Optional
from pydantic import BaseModel


class ClinicScheduleResponse(BaseModel):
    id: str
    day_of_week: int
    is_open: bool
    morning_start: Optional[time] = None
    morning_end: Optional[time] = None
    evening_start: Optional[time] = None
    evening_end: Optional[time] = None
    slot_duration_minutes: int

    model_config = {"from_attributes": True}


class ClinicScheduleUpdate(BaseModel):
    is_open: Optional[bool] = None
    morning_start: Optional[time] = None
    morning_end: Optional[time] = None
    evening_start: Optional[time] = None
    evening_end: Optional[time] = None
    slot_duration_minutes: Optional[int] = None


class BlockedDateCreate(BaseModel):
    blocked_date: date
    reason: Optional[str] = None


class BlockedDateResponse(BaseModel):
    id: str
    blocked_date: date
    reason: Optional[str] = None

    model_config = {"from_attributes": True}
