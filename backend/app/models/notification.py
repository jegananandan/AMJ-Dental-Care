import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="general")
    related_appointment_id = Column(String(36), ForeignKey("appointments.id"), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    # Relationships
    user = relationship("User", back_populates="notifications")
    related_appointment = relationship("Appointment", back_populates="notifications")


class WhatsAppLog(Base):
    __tablename__ = "whatsapp_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    appointment_id = Column(String(36), ForeignKey("appointments.id"), nullable=True)
    to_number = Column(String(20), nullable=False)
    message_type = Column(String(50), nullable=False)
    status = Column(
        Enum("sent", "failed", "pending", name="whatsapp_status"),
        default="pending",
    )
    provider_message_id = Column(String(200), nullable=True)
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), default=utcnow)
    retry_count = Column(Integer, default=0)

    # Relationships
    appointment = relationship("Appointment", back_populates="whatsapp_logs")
