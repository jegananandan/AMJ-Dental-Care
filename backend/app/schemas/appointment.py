from datetime import date, datetime, time
from typing import List, Optional
from pydantic import BaseModel


class AppointmentCreate(BaseModel):
    service_id: str
    specialist_id: Optional[str] = None
    appointment_date: date
    appointment_time: time
    patient_notes: Optional[str] = None
    patient_full_name: Optional[str] = None
    patient_dob: Optional[date] = None
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = None
    patient_mobile_number: Optional[str] = None


class AppointmentResponse(BaseModel):
    id: str
    patient_id: str
    specialist_id: Optional[str] = None
    service_id: str
    appointment_date: date
    appointment_time: time
    duration_minutes: int
    status: str
    patient_notes: Optional[str] = None
    admin_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    email_status: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AppointmentDetailResponse(AppointmentResponse):
    specialist_name: Optional[str] = None
    service_name: Optional[str] = None
    patient_name: Optional[str] = None


class AppointmentApprove(BaseModel):
    admin_notes: Optional[str] = None


class AppointmentReject(BaseModel):
    rejection_reason: str
    admin_notes: Optional[str] = None


class AppointmentReschedule(BaseModel):
    appointment_date: date
    appointment_time: time
    admin_notes: Optional[str] = None


class TimeSlot(BaseModel):
    time: str
    is_available: bool
