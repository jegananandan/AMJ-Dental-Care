import logging
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.notification import WhatsAppLog

logger = logging.getLogger(__name__)


class WhatsAppService:
    def __init__(self):
        self.api_url = settings.WHATSAPP_API_URL
        self.phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
        self.access_token = settings.WHATSAPP_ACCESS_TOKEN

    def _send_template(
        self,
        to_number: str,
        template_name: str,
        components: list,
        db: Optional[Session] = None,
        appointment_id: Optional[str] = None,
        message_type: str = "template",
    ) -> tuple[bool, Optional[str], Optional[str]]:
        """Send a WhatsApp template message and optionally log to DB.
        Returns (success, provider_message_id, error_message).
        """
        if settings.DEV_MODE or not self.access_token or not self.phone_number_id:
            logger.info(
                f"[DEV MODE] WhatsApp to {to_number}: template={template_name}, components={components}"
            )
            if db and appointment_id:
                log = WhatsAppLog(
                    appointment_id=appointment_id,
                    to_number=to_number,
                    message_type=message_type,
                    status="sent",
                    provider_message_id="dev-mode-simulated",
                )
                db.add(log)
                db.commit()
            return True, "dev-mode-simulated", None

        url = f"{self.api_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "to": to_number,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "en"},
                "components": components,
            },
        }

        try:
            with httpx.Client(timeout=10) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                msg_id = None
                if isinstance(data.get("messages"), list) and data["messages"]:
                    msg_id = data["messages"][0].get("id")
                if db and appointment_id:
                    log = WhatsAppLog(
                        appointment_id=appointment_id,
                        to_number=to_number,
                        message_type=message_type,
                        status="sent",
                        provider_message_id=msg_id,
                    )
                    db.add(log)
                    db.commit()
                return True, msg_id, None
        except Exception as e:
            err = str(e)
            logger.error(f"WhatsApp API error: {err}")
            if db and appointment_id:
                log = WhatsAppLog(
                    appointment_id=appointment_id,
                    to_number=to_number,
                    message_type=message_type,
                    status="failed",
                    error_message=err,
                )
                db.add(log)
                db.commit()
            return False, None, err

    def send_otp(self, to_number: str, otp: str) -> bool:
        """Send OTP via WhatsApp."""
        ok, _, _ = self._send_template(
            to_number=to_number,
            template_name=settings.WHATSAPP_TEMPLATE_OTP,
            components=[
                {
                    "type": "body",
                    "parameters": [{"type": "text", "text": otp}],
                }
            ],
            message_type="otp",
        )
        return ok

    def send_appointment_approval(
        self,
        appointment,
        patient_name: str,
        to_number: str,
        db: Optional[Session] = None,
    ) -> bool:
        """Send appointment approval notification."""
        ok, _, _ = self._send_template(
            to_number=to_number,
            template_name=settings.WHATSAPP_TEMPLATE_APPROVAL,
            components=[
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": patient_name},
                        {"type": "text", "text": str(appointment.appointment_date)},
                        {"type": "text", "text": str(appointment.appointment_time)},
                    ],
                }
            ],
            db=db,
            appointment_id=appointment.id,
            message_type="appointment_approved",
        )
        return ok

    def send_appointment_rejection(
        self,
        appointment,
        patient_name: str,
        to_number: str,
        reason: str,
        db: Optional[Session] = None,
    ) -> bool:
        """Send appointment rejection notification."""
        ok, _, _ = self._send_template(
            to_number=to_number,
            template_name=settings.WHATSAPP_TEMPLATE_REJECTION,
            components=[
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": patient_name},
                        {"type": "text", "text": reason or "Schedule unavailable"},
                    ],
                }
            ],
            db=db,
            appointment_id=appointment.id,
            message_type="appointment_rejected",
        )
        return ok

    def send_appointment_reschedule(
        self,
        appointment,
        patient_name: str,
        to_number: str,
        old_date: str,
        old_time: str,
        db: Optional[Session] = None,
    ) -> bool:
        """Send reschedule notification."""
        ok, _, _ = self._send_template(
            to_number=to_number,
            template_name=settings.WHATSAPP_TEMPLATE_RESCHEDULE,
            components=[
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": patient_name},
                        {"type": "text", "text": old_date},
                        {"type": "text", "text": old_time},
                        {"type": "text", "text": str(appointment.appointment_date)},
                        {"type": "text", "text": str(appointment.appointment_time)},
                    ],
                }
            ],
            db=db,
            appointment_id=appointment.id,
            message_type="appointment_rescheduled",
        )
        return ok

    def notify_admin_new_booking(
        self,
        appointment,
        patient_name: str,
        service_name: str,
        db: Optional[Session] = None,
    ) -> bool:
        """Notify admin about new booking."""
        if settings.DEV_MODE or not settings.WHATSAPP_ADMIN_NUMBER or not self.access_token:
            logger.info(
                f"[DEV MODE] Admin notification: New booking {appointment.id} by {patient_name} for {service_name} on {appointment.appointment_date} {appointment.appointment_time}"
            )
            return True
        ok, _, _ = self._send_template(
            to_number=settings.WHATSAPP_ADMIN_NUMBER,
            template_name="amj_admin_new_booking",
            components=[
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": patient_name},
                        {"type": "text", "text": service_name},
                        {"type": "text", "text": str(appointment.appointment_date)},
                    ],
                }
            ],
            db=db,
            appointment_id=appointment.id,
            message_type="admin_new_booking",
        )
        return ok


whatsapp_service = WhatsAppService()
