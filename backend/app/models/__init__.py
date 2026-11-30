# Import all models to ensure they are registered with SQLAlchemy
from app.models.user import User, OTPVerification
from app.models.patient import PatientProfile
from app.models.admin import Admin, AdminLoginAttempt
from app.models.specialist import Specialist
from app.models.service import DentalService
from app.models.appointment import Appointment, AppointmentDocument
from app.models.schedule import ClinicSchedule, BlockedDate, DoctorAvailability
from app.models.activity import ClinicActivity
from app.models.notification import Notification, WhatsAppLog
from app.models.audit import AuditLog
from app.models.settings import ClinicSettings

__all__ = [
    "User",
    "OTPVerification",
    "PatientProfile",
    "Admin",
    "AdminLoginAttempt",
    "Specialist",
    "DentalService",
    "Appointment",
    "AppointmentDocument",
    "ClinicSchedule",
    "BlockedDate",
    "DoctorAvailability",
    "ClinicActivity",
    "Notification",
    "WhatsAppLog",
    "AuditLog",
    "ClinicSettings",
]
