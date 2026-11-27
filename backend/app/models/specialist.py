import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from app.database.database import Base

# Association table for many-to-many
specialist_service_table = Table(
    "specialist_services",
    Base.metadata,
    Column("specialist_id", String(36), ForeignKey("specialists.id"), primary_key=True),
    Column("service_id", String(36), ForeignKey("dental_services.id"), primary_key=True),
)


def utcnow():
    return datetime.now(timezone.utc)


class Specialist(Base):
    __tablename__ = "specialists"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = Column(String(100), nullable=False)
    specialty = Column(String(100), nullable=False)
    experience_years = Column(Integer, default=0)
    description = Column(String(1000), nullable=True)
    photo_url = Column(String(500), nullable=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    # Relationships
    services = relationship("DentalService", secondary=specialist_service_table, back_populates="specialists")
    appointments = relationship("Appointment", back_populates="specialist")
    availability = relationship("DoctorAvailability", back_populates="specialist", cascade="all, delete-orphan")
