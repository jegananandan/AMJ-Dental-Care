import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Time
from sqlalchemy.orm import relationship

from app.database.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ClinicSchedule(Base):
    __tablename__ = "clinic_schedules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    day_of_week = Column(Integer, nullable=False)  # 0=Monday..6=Sunday
    is_open = Column(Boolean, default=True)
    morning_start = Column(Time, nullable=True)
    morning_end = Column(Time, nullable=True)
    evening_start = Column(Time, nullable=True)
    evening_end = Column(Time, nullable=True)
    slot_duration_minutes = Column(Integer, default=30)


class BlockedDate(Base):
    __tablename__ = "blocked_dates"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    blocked_date = Column(Date, nullable=False, unique=True)
    reason = Column(String(500), nullable=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class DoctorAvailability(Base):
    __tablename__ = "doctor_availability"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    specialist_id = Column(String(36), ForeignKey("specialists.id"), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True)
    custom_start = Column(Time, nullable=True)
    custom_end = Column(Time, nullable=True)

    # Relationships
    specialist = relationship("Specialist", back_populates="availability")
