from email.message import EmailMessage
import logging
import smtplib
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    def _is_configured(self) -> bool:
        return bool(
            settings.SMTP_HOST
            and settings.SMTP_PORT
            and settings.SMTP_USERNAME
            and settings.SMTP_PASSWORD
        )

    def send_otp_email(self, to_email: str, otp: str) -> tuple[bool, Optional[str]]:
        """Send a branded AMJ Dental Care OTP email using SMTP TLS (port 587).
        Returns (success, error_message). Never logs SMTP_PASSWORD or production OTPs.
        """
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info("[DEV MODE] SMTP not configured; email OTP simulated for %s", to_email)
                return True, None
            logger.error("SMTP credentials are not configured in production mode")
            return False, "Email OTP service is not configured."

        from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME

        msg = EmailMessage()
        msg["Subject"] = "AMJ Dental Care — Your Verification Code"
        msg["From"] = f"AMJ Dental Care <{from_email}>"
        msg["To"] = to_email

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

        msg.set_content(plain_body)
        msg.add_alternative(html_body, subtype="html")

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            logger.info("Sent OTP email to %s via %s:%s", to_email, settings.SMTP_HOST, settings.SMTP_PORT)
            return True, None
        except Exception as exc:
            logger.error("Failed to send OTP email to %s: %s", to_email, type(exc).__name__)
            return False, "Unable to send verification email. Please check your email address or try again."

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
        """Send appointment confirmation email with generated PDF attached via Gmail SMTP TLS."""
        if not self._is_configured():
            if settings.DEV_MODE:
                logger.info(
                    "[DEV MODE] SMTP not configured; confirmation email simulated for %s (appt=%s)",
                    to_email,
                    appointment_id,
                )
                return True, None
            return False, "Email service is not configured."

        from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME
        msg = EmailMessage()
        msg["Subject"] = "Appointment Confirmation – AMJ Dental Care"
        msg["From"] = f"AMJ Dental Care <{from_email}>"
        msg["To"] = to_email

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
        msg.set_content(plain_body)
        msg.add_alternative(html_body, subtype="html")

        if pdf_path:
            try:
                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()
                msg.add_attachment(
                    pdf_bytes,
                    maintype="application",
                    subtype="pdf",
                    filename=f"AMJ-Dental-Confirmation-{appointment_id[:8]}.pdf",
                )
            except Exception as exc:
                logger.error("Failed to attach PDF %s: %s", pdf_path, type(exc).__name__)

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            logger.info("Sent confirmation email to %s for appointment %s", to_email, appointment_id)
            return True, None
        except Exception as exc:
            logger.error("Failed to send confirmation email for %s: %s", appointment_id, type(exc).__name__)
            return False, f"Email delivery failed ({type(exc).__name__})."


email_service = EmailService()
