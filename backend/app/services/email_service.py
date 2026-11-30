import base64
import logging
import os
from pathlib import Path
from typing import Optional

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


class EmailService:
    def _get_api_key(self) -> str:
        return (getattr(settings, "BREVO_API_KEY", "") or os.getenv("BREVO_API_KEY", "")).strip()

    def _get_from_email(self) -> str:
        return (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME or "").strip()

    def _is_configured(self) -> bool:
        return bool(self._get_api_key() and self._get_from_email())

    def _build_branded_html(
        self,
        heading: str,
        intro_html: str,
        rows: list[tuple[str, str]],
        outro_html: str = "",
        badge_text: Optional[str] = None,
        badge_color: str = "#0B3478",
    ) -> str:
        badge_block = ""
        if badge_text:
            badge_block = (
                f'<div style="display:inline-block;padding:4px 12px;border-radius:999px;'
                f'background:{badge_color};color:#FFFFFF;font-size:12px;font-weight:700;'
                f'margin-bottom:12px;">{badge_text}</div>'
            )

        rows_html = "".join(
            f'<tr><td style="padding:6px 8px;color:#6B7C93;"><strong>{k}:</strong></td>'
            f'<td style="padding:6px 8px;color:#152C49;">{v}</td></tr>'
            for k, v in rows
        )

        return f"""\
<!DOCTYPE html>
<html>
  <body style="margin:0;padding:0;background-color:#F4F8FC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#152C49;">
    <table width="100%" cellpadding="0" cellspacing="0" style="padding:28px 16px;">
      <tr>
        <td align="center">
          <table width="100%" cellpadding="0" cellspacing="0" style="max-width:540px;background:#FFFFFF;border-radius:12px;border:1px solid #DDE5F0;overflow:hidden;">
            <tr>
              <td style="background:#0B3478;padding:22px 26px;text-align:center;">
                <div style="font-size:21px;font-weight:800;color:#FFFFFF;">AMJ Dental Care</div>
                <div style="font-size:12.5px;color:#08B9D8;margin-top:4px;font-weight:600;">Your Smile, Our Priority</div>
              </td>
            </tr>
            <tr>
              <td style="padding:26px;">
                {badge_block}
                <h2 style="margin:0 0 10px 0;font-size:18px;color:#152C49;">{heading}</h2>
                <p style="margin:0 0 16px 0;font-size:14px;line-height:1.6;color:#6B7C93;">
                  {intro_html}
                </p>
                <table width="100%" cellpadding="0" cellspacing="0" style="background:#F4F8FC;border-radius:8px;border:1px solid #DDE5F0;font-size:13.5px;">
                  {rows_html}
                </table>
                <p style="margin:16px 0 0 0;font-size:13px;line-height:1.5;color:#6B7C93;">
                  {outro_html or "For any assistance, call us at <strong>9080096453</strong> or email <strong>amjdentalcare@gmail.com</strong>."}
                </p>
              </td>
            </tr>
            <tr>
              <td style="background:#F4F8FC;padding:12px 26px;text-align:center;font-size:12px;color:#6B7C93;border-top:1px solid #DDE5F0;">
                AMJ Dental Care &middot; Dr. Jayasree &middot; Phone: 9080096453
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""

    def _build_pdf_attachment(self, pdf_path: Optional[str], appointment_id: str, prefix: str = "AMJ-Dental") -> Optional[dict[str, str]]:
        if not pdf_path or not Path(pdf_path).exists():
            return None
        try:
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()
            return {
                "content": base64.b64encode(pdf_bytes).decode("ascii"),
                "name": f"{prefix}-{appointment_id[:8]}.pdf",
            }
        except Exception as exc:
            logger.error("Failed to read/encode PDF for appointment %s: %s", appointment_id, type(exc).__name__)
            return None

    def _send_brevo_email(
        self,
        to_email: str,
        subject: str,
        plain_body: str,
        html_body: str,
        attachment: Optional[dict[str, str]] = None,
    ) -> tuple[bool, Optional[str]]:
        """Send an email via Brevo Transactional Email HTTPS API.
        Never logs the API key, OTPs, or patient PII.
        """
        api_key = self._get_api_key()
        from_email = self._get_from_email()

        payload: dict = {
            "sender": {"name": "AMJ Dental Care", "email": from_email},
            "to": [{"email": to_email}],
            "subject": subject,
            "textContent": plain_body,
            "htmlContent": html_body,
        }
        if attachment:
            payload["attachment"] = [attachment]

        headers = {
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(BREVO_API_URL, json=payload, headers=headers)
                response.raise_for_status()
            return True, None
        except httpx.TimeoutException:
            logger.error("Brevo API request timed out")
            return False, "Email service timed out. Please try again."
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            logger.error("Brevo API returned HTTP %s", status_code)
            return False, f"Email delivery failed (HTTP {status_code})."
        except httpx.RequestError as exc:
            logger.error("Brevo API connection error: %s", type(exc).__name__)
            return False, "Unable to reach email service. Please try again."
        except Exception as exc:
            logger.error("Unexpected error sending email: %s", type(exc).__name__)
            return False, "Unable to send email. Please try again."

    def send_otp_email(self, to_email: str, otp: str) -> tuple[bool, Optional[str]]:
        """Send a branded AMJ Dental Care OTP email using Brevo Transactional Email API."""
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; OTP email simulated")
                return True, None
            logger.error("Brevo API key or sender email is not configured in production mode")
            return False, "Email OTP service is not configured."

        subject = "AMJ Dental Care — Your Verification Code"

        plain_body = (
            f"Hello,\n\n"
            f"Your one-time verification code for AMJ Dental Care is: {otp}\n\n"
            f"This code will expire in {settings.OTP_EXPIRE_MINUTES} minutes.\n"
            f"If you did not request this code, please ignore this email.\n\n"
            f"Warm regards,\n"
            f"AMJ Dental Care\n"
            f"Your Smile, Our Priority\n"
        )

        html_body = f"""\
<!DOCTYPE html>
<html>
  <body style="margin:0;padding:0;background-color:#F4F8FC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#152C49;">
    <table width="100%" cellpadding="0" cellspacing="0" style="padding:32px 16px;">
      <tr>
        <td align="center">
          <table width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#FFFFFF;border-radius:12px;border:1px solid #DDE5F0;overflow:hidden;">
            <tr>
              <td style="background:#0B3478;padding:24px 28px;text-align:center;">
                <div style="font-size:22px;font-weight:800;color:#FFFFFF;letter-spacing:0.5px;">AMJ Dental Care</div>
                <div style="font-size:13px;color:#08B9D8;margin-top:4px;font-weight:600;">Your Smile, Our Priority</div>
              </td>
            </tr>
            <tr>
              <td style="padding:28px;">
                <h2 style="margin:0 0 12px 0;font-size:18px;color:#152C49;">Verification Code</h2>
                <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;color:#6B7C93;">
                  Use the following 6-digit verification code to sign in to your AMJ Dental Care account:
                </p>
                <div style="background:#F4F8FC;border:1.5px solid #08B9D8;border-radius:10px;padding:18px;text-align:center;margin-bottom:20px;">
                  <span style="font-size:30px;font-weight:800;letter-spacing:8px;color:#0B3478;">{otp}</span>
                </div>
                <p style="margin:0 0 8px 0;font-size:13px;color:#6B7C93;">
                  This code expires in <strong>{settings.OTP_EXPIRE_MINUTES} minutes</strong>.
                </p>
                <p style="margin:0;font-size:12.5px;color:#6B7C93;">
                  For your security, never share this code with anyone. If you did not request this login, you can safely ignore this email.
                </p>
              </td>
            </tr>
            <tr>
              <td style="background:#F4F8FC;padding:14px 28px;text-align:center;font-size:12px;color:#6B7C93;border-top:1px solid #DDE5F0;">
                AMJ Dental Care &middot; Dr. Jayasree &middot; Phone: 9080096453
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""
        ok, err = self._send_brevo_email(
            to_email=to_email,
            subject=subject,
            plain_body=plain_body,
            html_body=html_body,
        )
        if ok:
            logger.info("Sent OTP email via Brevo API")
            return True, None
        return False, err or "Unable to send verification email. Please check your email address or try again."

    def send_appointment_confirmation_email(
        self,
        to_email: str,
        patient_name: str,
        appointment_id: str,
        service_name: str,
        doctor_name: str,
        appt_date: str,
        appt_time: str,
        pdf_path: Optional[str] = None,
        is_pending: bool = False,
    ) -> tuple[bool, Optional[str]]:
        """Send booking request acknowledgement (is_pending=True) or confirmed approval email (is_pending=False)."""
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; booking email simulated for appt=%s", appointment_id)
                return True, None
            return False, "Email service is not configured."

        if is_pending:
            subject = "Appointment Request Received – AMJ Dental Care"
            heading = "Appointment Request Received"
            badge_text = "Pending Clinic Approval"
            badge_color = "#E58E26"
            intro_plain = (
                f"Hello {patient_name},\n\n"
                "Thank you for submitting your appointment request at AMJ Dental Care. "
                "Your request is currently pending review by our clinic team. We will send another email once it is approved."
            )
            intro_html = (
                f"Hello <strong style='color:#152C49;'>{patient_name}</strong>, thank you for submitting your appointment request at "
                "AMJ Dental Care. Your request is currently <strong>pending review</strong> by our clinic team, and we will notify you by email once it is confirmed."
            )
            pdf_prefix = "AMJ-Dental-Request"
        else:
            subject = "Appointment Confirmed – AMJ Dental Care"
            heading = "Appointment Confirmed"
            badge_text = "Confirmed"
            badge_color = "#19A974"
            intro_plain = (
                f"Hello {patient_name},\n\n"
                "Great news! Your appointment at AMJ Dental Care has been APPROVED and CONFIRMED."
            )
            intro_html = (
                f"Hello <strong style='color:#152C49;'>{patient_name}</strong>, great news! Your appointment at "
                "AMJ Dental Care has been <strong>approved and confirmed</strong>. Please arrive 10 minutes early."
            )
            pdf_prefix = "AMJ-Dental-Confirmation"

        plain_body = (
            f"{intro_plain}\n\n"
            f"Reference ID: {appointment_id}\n"
            f"Service: {service_name}\n"
            f"Doctor: {doctor_name}\n"
            f"Date: {appt_date}\n"
            f"Time: {appt_time}\n\n"
            f"Please find your appointment summary PDF attached.\n\n"
            f"AMJ Dental Care\n"
            f"Phone: 9080096453 | Email: amjdentalcare@gmail.com\n"
        )
        html_body = self._build_branded_html(
            heading=heading,
            intro_html=intro_html,
            rows=[
                ("Reference ID", appointment_id),
                ("Service", service_name),
                ("Doctor", doctor_name),
                ("Date", appt_date),
                ("Time", appt_time),
            ],
            badge_text=badge_text,
            badge_color=badge_color,
        )
        attachment = self._build_pdf_attachment(pdf_path, appointment_id, prefix=pdf_prefix)
        ok, err = self._send_brevo_email(
            to_email=to_email,
            subject=subject,
            plain_body=plain_body,
            html_body=html_body,
            attachment=attachment,
        )
        if ok:
            logger.info("Sent %s email for appointment %s", "pending-request" if is_pending else "approval", appointment_id)
            return True, None
        return False, err or "Email delivery failed."

    def send_appointment_approval_email(
        self,
        to_email: str,
        patient_name: str,
        appointment_id: str,
        service_name: str,
        doctor_name: str,
        appt_date: str,
        appt_time: str,
        pdf_path: Optional[str] = None,
    ) -> tuple[bool, Optional[str]]:
        return self.send_appointment_confirmation_email(
            to_email=to_email,
            patient_name=patient_name,
            appointment_id=appointment_id,
            service_name=service_name,
            doctor_name=doctor_name,
            appt_date=appt_date,
            appt_time=appt_time,
            pdf_path=pdf_path,
            is_pending=False,
        )

    def send_appointment_rejection_email(
        self,
        to_email: str,
        patient_name: str,
        appointment_id: str,
        service_name: str,
        doctor_name: str,
        appt_date: str,
        appt_time: str,
        reason: str,
        pdf_path: Optional[str] = None,
    ) -> tuple[bool, Optional[str]]:
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; rejection email simulated for appt=%s", appointment_id)
                return True, None
            return False, "Email service is not configured."

        subject = "Appointment Update – AMJ Dental Care"
        reason_text = reason or "Requested slot is unavailable"
        plain_body = (
            f"Hello {patient_name},\n\n"
            f"We regret to inform you that your requested appointment at AMJ Dental Care could not be approved for the requested slot.\n\n"
            f"Reference ID: {appointment_id}\n"
            f"Service: {service_name}\n"
            f"Doctor: {doctor_name}\n"
            f"Requested Date: {appt_date}\n"
            f"Requested Time: {appt_time}\n"
            f"Reason: {reason_text}\n\n"
            f"Please contact us at 9080096453 or book another available slot in the app.\n\n"
            f"AMJ Dental Care\n"
        )
        html_body = self._build_branded_html(
            heading="Appointment Not Approved",
            intro_html=(
                f"Hello <strong style='color:#152C49;'>{patient_name}</strong>, we regret to inform you that your requested appointment "
                "could not be approved for the selected slot. Please book another available time or contact our clinic."
            ),
            rows=[
                ("Reference ID", appointment_id),
                ("Service", service_name),
                ("Doctor", doctor_name),
                ("Requested Date", appt_date),
                ("Requested Time", appt_time),
                ("Reason", reason_text),
            ],
            badge_text="Not Approved",
            badge_color="#E5484D",
        )
        attachment = self._build_pdf_attachment(pdf_path, appointment_id, prefix="AMJ-Dental-Notice")
        ok, err = self._send_brevo_email(to_email, subject, plain_body, html_body, attachment=attachment)
        if ok:
            logger.info("Sent rejection email for appointment %s", appointment_id)
            return True, None
        return False, err or "Email delivery failed."

    def send_appointment_reschedule_email(
        self,
        to_email: str,
        patient_name: str,
        appointment_id: str,
        service_name: str,
        doctor_name: str,
        old_date: str,
        old_time: str,
        new_date: str,
        new_time: str,
        reason: Optional[str] = None,
        pdf_path: Optional[str] = None,
    ) -> tuple[bool, Optional[str]]:
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; reschedule email simulated for appt=%s", appointment_id)
                return True, None
            return False, "Email service is not configured."

        subject = "Appointment Rescheduled – AMJ Dental Care"
        plain_body = (
            f"Hello {patient_name},\n\n"
            f"Your appointment at AMJ Dental Care has been rescheduled to a new date and time.\n\n"
            f"Reference ID: {appointment_id}\n"
            f"Service: {service_name}\n"
            f"Doctor: {doctor_name}\n"
            f"Previous Date & Time: {old_date} at {old_time}\n"
            f"New Date & Time: {new_date} at {new_time}\n"
            + (f"Notes: {reason}\n" if reason else "")
            + "\nAMJ Dental Care\nPhone: 9080096453 | Email: amjdentalcare@gmail.com\n"
        )
        rows = [
            ("Reference ID", appointment_id),
            ("Service", service_name),
            ("Doctor", doctor_name),
            ("Previous Slot", f"{old_date} at {old_time}"),
            ("New Date", new_date),
            ("New Time", new_time),
        ]
        if reason:
            rows.append(("Notes", reason))

        html_body = self._build_branded_html(
            heading="Appointment Rescheduled",
            intro_html=(
                f"Hello <strong style='color:#152C49;'>{patient_name}</strong>, your appointment at AMJ Dental Care "
                "has been rescheduled to the updated date and time below."
            ),
            rows=rows,
            badge_text="Rescheduled",
            badge_color="#08B9D8",
        )
        attachment = self._build_pdf_attachment(pdf_path, appointment_id, prefix="AMJ-Dental-Reschedule")
        ok, err = self._send_brevo_email(to_email, subject, plain_body, html_body, attachment=attachment)
        if ok:
            logger.info("Sent reschedule email for appointment %s", appointment_id)
            return True, None
        return False, err or "Email delivery failed."

    def send_appointment_cancellation_email(
        self,
        to_email: str,
        patient_name: str,
        appointment_id: str,
        service_name: str,
        doctor_name: str,
        appt_date: str,
        appt_time: str,
        cancelled_by: str = "clinic",
    ) -> tuple[bool, Optional[str]]:
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; cancellation email simulated for appt=%s", appointment_id)
                return True, None
            return False, "Email service is not configured."

        subject = "Appointment Cancelled – AMJ Dental Care"
        who_text = "by the clinic" if cancelled_by == "clinic" else "as requested"
        plain_body = (
            f"Hello {patient_name},\n\n"
            f"Your appointment at AMJ Dental Care has been cancelled {who_text}.\n\n"
            f"Reference ID: {appointment_id}\n"
            f"Service: {service_name}\n"
            f"Doctor: {doctor_name}\n"
            f"Date: {appt_date}\n"
            f"Time: {appt_time}\n\n"
            f"If you would like to book another appointment, please use the AMJ Dental Care app or call 9080096453.\n\n"
            f"AMJ Dental Care\n"
        )
        html_body = self._build_branded_html(
            heading="Appointment Cancelled",
            intro_html=(
                f"Hello <strong style='color:#152C49;'>{patient_name}</strong>, your appointment at AMJ Dental Care "
                f"has been cancelled {who_text}."
            ),
            rows=[
                ("Reference ID", appointment_id),
                ("Service", service_name),
                ("Doctor", doctor_name),
                ("Date", appt_date),
                ("Time", appt_time),
            ],
            badge_text="Cancelled",
            badge_color="#6B7C93",
        )
        ok, err = self._send_brevo_email(to_email, subject, plain_body, html_body)
        if ok:
            logger.info("Sent cancellation email for appointment %s", appointment_id)
            return True, None
        return False, err or "Email delivery failed."


email_service = EmailService()
