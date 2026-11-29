import base64
import logging
import os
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

    def _send_brevo_email(
        self,
        to_email: str,
        subject: str,
        plain_body: str,
        html_body: str,
        attachment: Optional[dict[str, str]] = None,
    ) -> tuple[bool, Optional[str]]:
        """Send an email via Brevo Transactional Email HTTPS API.
        Never logs the API key or OTP contents.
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
            logger.error("Brevo API request timed out while sending to %s", to_email)
            return False, "Email service timed out. Please try again."
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            logger.error("Brevo API returned HTTP %s for %s", status_code, to_email)
            return False, f"Email delivery failed (HTTP {status_code})."
        except httpx.RequestError as exc:
            logger.error("Brevo API connection error for %s: %s", to_email, type(exc).__name__)
            return False, "Unable to reach email service. Please try again."
        except Exception as exc:
            logger.error("Unexpected error sending email to %s: %s", to_email, type(exc).__name__)
            return False, "Unable to send email. Please try again."

    def send_otp_email(self, to_email: str, otp: str) -> tuple[bool, Optional[str]]:
        """Send a branded AMJ Dental Care OTP email using Brevo Transactional Email API.
        Returns (success, error_message). Never logs API key or OTPs.
        """
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] Brevo API not configured; email OTP simulated for %s", to_email)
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
            logger.info("Sent OTP email to %s via Brevo API", to_email)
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
    ) -> tuple[bool, Optional[str]]:
        """Send appointment confirmation email with generated PDF attached via Brevo API."""
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info(
                    "[DEV MODE] Brevo API not configured; confirmation email simulated for %s (appt=%s)",
                    to_email,
                    appointment_id,
                )
                return True, None
            return False, "Email service is not configured."

        subject = "Appointment Confirmation – AMJ Dental Care"

        plain_body = (
            f"Hello {patient_name},\n\n"
            f"Your appointment request at AMJ Dental Care has been received.\n\n"
            f"Reference ID: {appointment_id}\n"
            f"Service: {service_name}\n"
            f"Doctor: {doctor_name}\n"
            f"Date: {appt_date}\n"
            f"Time: {appt_time}\n\n"
            f"Please find your appointment confirmation PDF attached.\n\n"
            f"AMJ Dental Care\n"
            f"Phone: 9080096453 | Email: amjdentalcare@gmail.com\n"
        )
        html_body = f"""\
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
                <h2 style="margin:0 0 10px 0;font-size:18px;color:#152C49;">Appointment Confirmation</h2>
                <p style="margin:0 0 16px 0;font-size:14px;line-height:1.6;color:#6B7C93;">
                  Hello <strong style="color:#152C49;">{patient_name}</strong>, thank you for booking with AMJ Dental Care. Your appointment confirmation PDF is attached to this email.
                </p>
                <table width="100%" cellpadding="6" cellspacing="0" style="background:#F4F8FC;border-radius:8px;border:1px solid #DDE5F0;font-size:13.5px;">
                  <tr><td><strong>Reference ID:</strong></td><td>{appointment_id}</td></tr>
                  <tr><td><strong>Service:</strong></td><td>{service_name}</td></tr>
                  <tr><td><strong>Doctor:</strong></td><td>{doctor_name}</td></tr>
                  <tr><td><strong>Date:</strong></td><td>{appt_date}</td></tr>
                  <tr><td><strong>Time:</strong></td><td>{appt_time}</td></tr>
                </table>
                <p style="margin:16px 0 0 0;font-size:13px;color:#6B7C93;">
                  For any assistance, call us at <strong>9080096453</strong> or email <strong>amjdentalcare@gmail.com</strong>.
                </p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>
"""

        attachment = None
        if pdf_path:
            try:
                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()
                attachment = {
                    "content": base64.b64encode(pdf_bytes).decode("ascii"),
                    "name": f"AMJ-Dental-Confirmation-{appointment_id[:8]}.pdf",
                }
            except Exception as exc:
                logger.error("Failed to read/encode PDF %s: %s", pdf_path, type(exc).__name__)

        ok, err = self._send_brevo_email(
            to_email=to_email,
            subject=subject,
            plain_body=plain_body,
            html_body=html_body,
            attachment=attachment,
        )
        if ok:
            logger.info("Sent confirmation email to %s for appointment %s via Brevo API", to_email, appointment_id)
            return True, None
        return False, err or "Email delivery failed."


email_service = EmailService()
