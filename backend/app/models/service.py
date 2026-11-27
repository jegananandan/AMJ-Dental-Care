import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.database.database import Base
from app.models.specialist import specialist_service_table


def utcnow():
    return datetime.now(timezone.utc)


class DentalService(Base):
    __tablename__ = "dental_services"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    description = Column(String(1000), nullable=True)
    image_url = Column(String(500), nullable=True)
    estimated_duration_minutes = Column(Integer, default=30)
    price = Column(Numeric(10, 2), nullable=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    # Relationships
    specialists = relationship("Specialist", secondary=specialist_service_table, back_populates="services")
    appointments = relationship("Appointment", back_populates="service")
