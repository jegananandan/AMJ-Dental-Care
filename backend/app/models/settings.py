import uuid

from sqlalchemy import Column, String

from app.database.database import Base


class ClinicSettings(Base):
    __tablename__ = "clinic_settings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    clinic_name = Column(String(200), default="AMJ Dental Care")
    address = Column(String(500), nullable=True)
    phone = Column(String(20), nullable=True)
    whatsapp_number = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    google_maps_url = Column(String(500), nullable=True)
    emergency_contact = Column(String(20), nullable=True)
    timezone = Column(String(50), default="Asia/Kolkata")
