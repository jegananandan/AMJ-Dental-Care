from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.schedule import BlockedDate, ClinicSchedule
from app.schemas.appointment import TimeSlot
from app.schemas.schedule import BlockedDateResponse, ClinicScheduleResponse
from app.services.appointment_service import appointment_service

router = APIRouter(prefix="/schedules", tags=["Schedules"])


@router.get("/clinic", response_model=List[ClinicScheduleResponse])
def get_clinic_schedule(db: Session = Depends(get_db)):
    """Get clinic weekly working hours."""
    return db.query(ClinicSchedule).order_by(ClinicSchedule.day_of_week).all()


@router.get("/blocked-dates", response_model=List[BlockedDateResponse])
def get_public_blocked_dates(db: Session = Depends(get_db)):
    """Get upcoming blocked/holiday dates."""
    return db.query(BlockedDate).order_by(BlockedDate.blocked_date).all()


@router.get("/slots", response_model=List[TimeSlot])
def get_slots(
    appointment_date: date = Query(...),
    service_id: str = Query(...),
    specialist_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Get available time slots for a date, service, and optional specialist."""
    return appointment_service.get_available_slots(db, appointment_date, service_id, specialist_id)
