import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Integer, String, Text, Time
from sqlalchemy.orm import relationship

from app.database.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(String(36), ForeignKey("patient_profiles.id"), nullable=False)
    specialist_id = Column(String(36), ForeignKey("specialists.id"), nullable=True)
    service_id = Column(String(36), ForeignKey("dental_services.id"), nullable=False)
    appointment_date = Column(Date, nullable=False)
    appointment_time = Column(Time, nullable=False)
    duration_minutes = Column(Integer, default=30)
    status = Column(
        Enum(
            "pending", "approved", "rejected", "rescheduled",
            "cancelled", "completed", "no_show",
            name="appointment_status"
        ),
        default="pending",
    )
    patient_notes = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    rescheduled_from_id = Column(String(36), ForeignKey("appointments.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approved_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    email_status = Column(String(20), nullable=True, default="pending")
    email_error = Column(Text, nullable=True)

    # Relationships
    patient = relationship("PatientProfile", back_populates="appointments", foreign_keys=[patient_id])
    specialist = relationship("Specialist", back_populates="appointments")
    service = relationship("DentalService", back_populates="appointments")
    rescheduled_from = relationship("Appointment", remote_side=[id], foreign_keys=[rescheduled_from_id])
    documents = relationship("AppointmentDocument", back_populates="appointment", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="related_appointment")
    whatsapp_logs = relationship("WhatsAppLog", back_populates="appointment", cascade="all, delete-orphan")


class AppointmentDocument(Base):
    __tablename__ = "appointment_documents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    appointment_id = Column(String(36), ForeignKey("appointments.id"), nullable=False)
    document_type = Column(
        Enum("confirmation", "rejection", "reschedule", name="document_type"),
        nullable=False,
    )
    file_path = Column(String(500), nullable=False)
    generated_at = Column(DateTime(timezone=True), default=utcnow)

    # Relationships
    appointment = relationship("Appointment", back_populates="documents")
