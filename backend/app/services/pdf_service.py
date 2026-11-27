import logging
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Color scheme
NAVY = (11 / 255, 52 / 255, 120 / 255)
CYAN = (8 / 255, 185 / 255, 216 / 255)
TEXT_DARK = (21 / 255, 44 / 255, 73 / 255)
LIGHT_BG = (244 / 255, 248 / 255, 252 / 255)


def _calculate_age(dob: Optional[date]) -> Optional[int]:
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PDFService:
    def __init__(self):
        self.output_dir = Path(settings.PDF_OUTPUT_DIR)
        self.output_dir.mkdir(exist_ok=True)

    def _get_filepath(self, appointment_id: str, doc_type: str) -> str:
        filename = f"{doc_type}_{appointment_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
        return str(self.output_dir / filename)

    def _build_pdf(
        self,
        filepath: str,
        title: str,
        rows: list[tuple[str, str]],
        note_text: Optional[str] = None,
    ) -> str:
        """Build a branded AMJ Dental Care PDF with logo header and structured table."""
        try:
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_CENTER, TA_LEFT
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.lib.units import cm
            from reportlab.platypus import (
                HRFlowable,
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )

            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                leftMargin=1.8 * cm,
                rightMargin=1.8 * cm,
                topMargin=1.6 * cm,
                bottomMargin=1.6 * cm,
            )
            story = []
            styles = getSampleStyleSheet()

            logo_style = ParagraphStyle(
                "LogoBox",
                parent=styles["Normal"],
                textColor=colors.white,
                fontSize=15,
                fontName="Helvetica-Bold",
                alignment=TA_CENTER,
            )
            header_style = ParagraphStyle(
                "Header",
                parent=styles["Title"],
                textColor=colors.Color(*NAVY),
                fontSize=20,
                fontName="Helvetica-Bold",
                spaceAfter=2,
                alignment=TA_LEFT,
            )
            sub_style = ParagraphStyle(
                "Sub",
                parent=styles["Normal"],
                textColor=colors.Color(*CYAN),
                fontSize=10.5,
                fontName="Helvetica-Bold",
                alignment=TA_LEFT,
            )
            title_style = ParagraphStyle(
                "DocTitle",
                parent=styles["Heading1"],
                textColor=colors.Color(*NAVY),
                fontSize=15,
                fontName="Helvetica-Bold",
                spaceBefore=12,
                spaceAfter=8,
                alignment=TA_CENTER,
            )
            label_style = ParagraphStyle(
                "CellLabel",
                parent=styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=10,
                textColor=colors.Color(*NAVY),
            )
            val_style = ParagraphStyle(
                "CellVal",
                parent=styles["Normal"],
                fontSize=10,
                textColor=colors.Color(*TEXT_DARK),
                leading=14,
            )
            note_style = ParagraphStyle(
                "Note",
                parent=styles["Normal"],
                fontSize=10,
                textColor=colors.Color(*TEXT_DARK),
                leading=15,
                spaceBefore=8,
            )
            footer_style = ParagraphStyle(
                "Footer",
                parent=styles["Normal"],
                fontSize=9,
                textColor=colors.gray,
                alignment=TA_CENTER,
                leading=13,
            )

            # Branded Header with AMJ Logo badge + Clinic Name
            logo_badge = Table([[Paragraph("AMJ", logo_style)]], colWidths=[1.8 * cm], rowHeights=[1.4 * cm])
            logo_badge.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.Color(*NAVY)),
                        ("BOX", (0, 0), (-1, -1), 1.5, colors.Color(*CYAN)),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ]
                )
            )
            clinic_info = [
                Paragraph("AMJ Dental Care", header_style),
                Paragraph("Your Smile, Our Priority", sub_style),
            ]
            header_table = Table([[logo_badge, clinic_info]], colWidths=[2.2 * cm, 14.8 * cm])
            header_table.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ]
                )
            )
            story.append(header_table)
            story.append(Spacer(1, 0.3 * cm))
            story.append(HRFlowable(width="100%", thickness=2, color=colors.Color(*CYAN)))
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 0.2 * cm))

            # Structured Details Table
            table_data = [
                [Paragraph(lbl, label_style), Paragraph(str(val), val_style)]
                for lbl, val in rows
            ]
            details_table = Table(table_data, colWidths=[5.2 * cm, 11.8 * cm])
            details_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, -1), colors.Color(*LIGHT_BG)),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDE5F0")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ]
                )
            )
            story.append(details_table)

            if note_text:
                story.append(Spacer(1, 0.4 * cm))
                story.append(Paragraph(note_text, note_style))

            story.append(Spacer(1, 0.8 * cm))
            story.append(HRFlowable(width="100%", thickness=0.75, color=colors.Color(*CYAN)))
            story.append(Spacer(1, 0.2 * cm))
            story.append(
                Paragraph(
                    "AMJ Dental Care | Phone: 9080096453 | Email: amjdentalcare@gmail.com<br/>"
                    f"Generated on {datetime.now().strftime('%d %B %Y at %I:%M %p IST')}",
                    footer_style,
                )
            )

            doc.build(story)
            logger.info("PDF generated: %s", filepath)
            return filepath
        except Exception as e:
            logger.error("PDF generation failed: %s", e)
            return ""

    def generate_confirmation(
        self,
        appointment,
        patient_name: str,
        service_name: str,
        specialist_name: Optional[str] = None,
        patient_dob: Optional[date] = None,
        patient_age: Optional[int] = None,
        patient_gender: Optional[str] = None,
        patient_mobile: Optional[str] = None,
        patient_email: Optional[str] = None,
        symptoms: Optional[str] = None,
    ) -> str:
        filepath = self._get_filepath(appointment.id, "confirmation")
        computed_age = patient_age if patient_age is not None else _calculate_age(patient_dob)
        rows = [
            ("Reference ID", appointment.id),
            ("Patient Full Name", patient_name or "Patient"),
            ("Date of Birth", patient_dob.strftime("%d %B %Y") if patient_dob else "Not provided"),
            ("Age", f"{computed_age} years" if computed_age is not None else "Not provided"),
            ("Gender", patient_gender or "Not provided"),
            ("Mobile Number", patient_mobile or "Not provided"),
            ("Email Address", patient_email or "Not provided"),
            ("Doctor", specialist_name or "Dr. Jayasree"),
            ("Service", service_name),
            ("Appointment Date", appointment.appointment_date.strftime("%d %B %Y")),
            ("Appointment Time", appointment.appointment_time.strftime("%I:%M %p")),
        ]
        if symptoms:
            rows.append(("Symptoms / Reason", symptoms))

        note = (
            "Thank you for booking with <b>AMJ Dental Care</b>. Please arrive 10 minutes before your scheduled time. "
            "For rescheduling or queries, call us at <b>9080096453</b> or email <b>amjdentalcare@gmail.com</b>."
        )
        return self._build_pdf(filepath, "Appointment Confirmation", rows, note)

    def generate_rejection(
        self, appointment, patient_name: str, service_name: str, reason: str
    ) -> str:
        filepath = self._get_filepath(appointment.id, "rejection")
        rows = [
            ("Reference ID", appointment.id),
            ("Patient Full Name", patient_name or "Patient"),
            ("Service", service_name),
            ("Requested Date", appointment.appointment_date.strftime("%d %B %Y")),
            ("Requested Time", appointment.appointment_time.strftime("%I:%M %p")),
            ("Reason", reason or "Requested slot unavailable"),
        ]
        note = "We apologize for the inconvenience. Please contact us at 9080096453 to reschedule."
        return self._build_pdf(filepath, "Appointment Not Approved", rows, note)

    def generate_reschedule(
        self,
        appointment,
        patient_name: str,
        service_name: str,
        old_date: str,
        old_time: str,
    ) -> str:
        filepath = self._get_filepath(appointment.id, "reschedule")
        rows = [
            ("Reference ID", appointment.id),
            ("Patient Full Name", patient_name or "Patient"),
            ("Service", service_name),
            ("Original Date", old_date),
            ("Original Time", old_time),
            ("New Date", appointment.appointment_date.strftime("%d %B %Y")),
            ("New Time", appointment.appointment_time.strftime("%I:%M %p")),
        ]
        note = "Your appointment has been rescheduled. Please contact 9080096453 if you need further changes."
        return self._build_pdf(filepath, "Appointment Rescheduled", rows, note)


pdf_service = PDFService()
