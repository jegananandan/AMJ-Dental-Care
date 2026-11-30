import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification

logger = logging.getLogger(__name__)


class NotificationService:
    def create_notification(
        self,
        db: Session,
        user_id: str,
        title: str,
        message: str,
        notification_type: str = "general",
        appointment_id: Optional[str] = None,
    ) -> Notification:
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            type=notification_type,
            related_appointment_id=appointment_id,
        )
        db.add(notif)
        db.commit()
        db.refresh(notif)
        return notif

    def notify_appointment_booked(self, db: Session, user_id: str, appointment_id: str, service_name: str):
        self.create_notification(
            db, user_id,
            title="Appointment Request Submitted",
            message=f"Your appointment request for {service_name} has been submitted and is pending approval.",
            notification_type="appointment",
            appointment_id=appointment_id,
        )

    def notify_appointment_approved(self, db: Session, user_id: str, appointment_id: str, date: str, time: str):
        self.create_notification(
            db, user_id,
            title="Appointment Approved",
            message=f"Your appointment on {date} at {time} has been approved.",
            notification_type="appointment",
            appointment_id=appointment_id,
        )

    def notify_appointment_rejected(self, db: Session, user_id: str, appointment_id: str, reason: str):
        self.create_notification(
            db, user_id,
            title="Appointment Not Approved",
            message=f"Your appointment request was not approved. Reason: {reason}",
            notification_type="appointment",
            appointment_id=appointment_id,
        )

    def notify_appointment_rescheduled(self, db: Session, user_id: str, appointment_id: str, new_date: str, new_time: str):
        self.create_notification(
            db, user_id,
            title="Appointment Rescheduled",
            message=f"Your appointment has been rescheduled to {new_date} at {new_time}.",
            notification_type="appointment",
            appointment_id=appointment_id,
        )

    def notify_appointment_cancelled(self, db: Session, user_id: str, appointment_id: str, date: str, time: str):
        self.create_notification(
            db, user_id,
            title="Appointment Cancelled",
            message=f"Your appointment on {date} at {time} was cancelled by the clinic.",
            notification_type="appointment",
            appointment_id=appointment_id,
        )


notification_service = NotificationService()
