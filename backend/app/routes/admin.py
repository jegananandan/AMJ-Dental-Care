import json
import logging
import math
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_admin
from app.database.database import get_db
from app.models.activity import ClinicActivity
from app.models.appointment import Appointment, AppointmentDocument
from app.models.audit import AuditLog
from app.models.notification import Notification, WhatsAppLog
from app.models.patient import PatientProfile
from app.models.schedule import BlockedDate, ClinicSchedule, DoctorAvailability
from app.models.service import DentalService
from app.models.settings import ClinicSettings
from app.models.specialist import Specialist
from app.models.user import User
from app.services.appointment_service import appointment_service
from app.services.email_service import email_service
from app.services.notification_service import notification_service
from app.services.pdf_service import pdf_service
from app.services.whatsapp_service import whatsapp_service
from app.utils.timezone import today_ist

router = APIRouter(prefix="/admin", tags=["Admin"])
logger = logging.getLogger(__name__)


def _log_audit(db: Session, user_id: str, action: str, entity_type: str, entity_id: str, details: dict):
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details, default=str),
        )
    )


def _sanitize_email_error(raw: Optional[str]) -> Optional[str]:
    """Return a safe, user-facing email error summary without provider internals or PII."""
    if not raw:
        return None
    allowed_exact = {
        "No patient email on record.",
        "Email service timed out. Please try again.",
        "Unable to reach email service. Please try again.",
        "Unable to send email. Please try again.",
        "Email OTP service is not configured.",
        "Email service is not configured.",
    }
    if raw in allowed_exact:
        return raw
    if raw.startswith("Email delivery failed (HTTP ") and raw.endswith(")."):
        return raw
    return "Email delivery failed. Please try again."


def _serialize_appointment(appt: Appointment, include_patient_pii: bool = False) -> dict:
    patient_dict = None
    if appt.patient:
        u = appt.patient.user
        patient_dict = {
            "id": appt.patient.id,
            "user_id": appt.patient.user_id,
            "full_name": appt.patient.full_name or "Patient",
            "mobile_number": f"{u.country_code}{u.mobile_number}" if u else "",
            "created_at": appt.patient.created_at.isoformat() if appt.patient.created_at else None,
        }
        if include_patient_pii:
            patient_dict.update(
                {
                    "email": appt.patient.email,
                    "dob": str(appt.patient.dob) if appt.patient.dob else None,
                    "gender": appt.patient.gender,
                    "address": appt.patient.address,
                }
            )
    specialist_dict = None
    if appt.specialist:
        specialist_dict = {
            "id": appt.specialist.id,
            "full_name": appt.specialist.full_name,
            "specialty": appt.specialist.specialty,
            "experience_years": appt.specialist.experience_years,
            "is_available": appt.specialist.is_available,
        }
    service_dict = None
    if appt.service:
        service_dict = {
            "id": appt.service.id,
            "name": appt.service.name,
            "estimated_duration_minutes": appt.service.estimated_duration_minutes,
            "price": float(appt.service.price) if appt.service.price is not None else None,
            "is_available": appt.service.is_available,
        }
    logs = [
        {
            "id": log.id,
            "appointment_id": log.appointment_id,
            "message_type": log.message_type,
            "status": log.status,
            "phone_number": log.to_number,
            "error_message": log.error_message,
            "sent_at": log.sent_at.isoformat() if log.sent_at else None,
            "created_at": log.sent_at.isoformat() if log.sent_at else None,
        }
        for log in (appt.whatsapp_logs or [])
    ]
    return {
        "id": appt.id,
        "patient_id": appt.patient_id,
        "specialist_id": appt.specialist_id,
        "service_id": appt.service_id,
        "appointment_date": str(appt.appointment_date),
        "appointment_time": appt.appointment_time.strftime("%H:%M:%S") if appt.appointment_time else "",
        "duration_minutes": appt.duration_minutes,
        "status": appt.status,
        "patient_notes": appt.patient_notes,
        "admin_notes": appt.admin_notes,
        "rejection_reason": appt.rejection_reason,
        "rescheduled_from_id": appt.rescheduled_from_id,
        "created_at": appt.created_at.isoformat() if appt.created_at else None,
        "approved_at": appt.approved_at.isoformat() if appt.approved_at else None,
        "approved_by": appt.approved_by,
        "patient_name": appt.patient.full_name if appt.patient else None,
        "specialist_name": appt.specialist.full_name if appt.specialist else None,
        "service_name": appt.service.name if appt.service else None,
        "email_status": appt.email_status,
        "email_error": _sanitize_email_error(appt.email_error),
        "patient": patient_dict,
        "specialist": specialist_dict,
        "service": service_dict,
        "whatsapp_logs": logs,
    }


@router.get("/stats")
@router.get("/stats/dashboard")
def get_stats(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Get dashboard statistics."""
    today = today_ist()
    total = db.query(Appointment).count()
    pending = db.query(Appointment).filter(Appointment.status == "pending").count()
    approved = db.query(Appointment).filter(Appointment.status == "approved").count()
    rejected = db.query(Appointment).filter(Appointment.status == "rejected").count()
    completed = db.query(Appointment).filter(Appointment.status == "completed").count()
    today_count = db.query(Appointment).filter(Appointment.appointment_date == today).count()
    approved_today = (
        db.query(Appointment)
        .filter(Appointment.appointment_date == today, Appointment.status == "approved")
        .count()
    )
    total_patients = db.query(PatientProfile).count()
    total_specialists = db.query(Specialist).filter(Specialist.is_available == True).count()

    recent = (
        db.query(Appointment)
        .options(
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
            joinedload(Appointment.specialist),
            joinedload(Appointment.service),
            joinedload(Appointment.whatsapp_logs),
        )
        .order_by(Appointment.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "today_appointments": today_count,
        "pending_requests": pending,
        "approved_today": approved_today,
        "total_patients": total_patients,
        "total_appointments": total,
        "pending_appointments": pending,
        "approved_appointments": approved,
        "rejected_appointments": rejected,
        "completed_appointments": completed,
        "total_specialists": total_specialists,
        "recent_appointments": [_serialize_appointment(a) for a in recent],
    }


@router.get("/appointments")
def list_all_appointments(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    date_filter: Optional[date] = Query(None, alias="date"),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    specialist_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List all appointments with pagination & filters."""
    query = db.query(Appointment).options(
        joinedload(Appointment.patient).joinedload(PatientProfile.user),
        joinedload(Appointment.specialist),
        joinedload(Appointment.service),
        joinedload(Appointment.whatsapp_logs),
    )
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    if date_filter:
        query = query.filter(Appointment.appointment_date == date_filter)
    if from_date:
        query = query.filter(Appointment.appointment_date >= from_date)
    if to_date:
        query = query.filter(Appointment.appointment_date <= to_date)
    if specialist_id:
        query = query.filter(Appointment.specialist_id == specialist_id)

    all_matching = query.order_by(
        Appointment.appointment_date.desc(), Appointment.appointment_time.desc()
    ).all()

    if search:
        q_lower = search.strip().lower()
        all_matching = [
            a
            for a in all_matching
            if q_lower in a.id.lower()
            or (a.patient and a.patient.full_name and q_lower in a.patient.full_name.lower())
            or (a.patient and a.patient.user and q_lower in a.patient.user.mobile_number.lower())
            or (a.service and q_lower in a.service.name.lower())
        ]

    total = len(all_matching)
    pages = max(1, math.ceil(total / size))
    start = (page - 1) * size
    sliced = all_matching[start : start + size]

    return {
        "items": [_serialize_appointment(a) for a in sliced],
        "total": total,
        "page": page,
        "size": size,
        "pages": pages,
    }


@router.get("/appointments/{appointment_id}")
def get_admin_appointment(
    appointment_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    appt = (
        db.query(Appointment)
        .options(
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
            joinedload(Appointment.specialist),
            joinedload(Appointment.service),
            joinedload(Appointment.whatsapp_logs),
        )
        .filter(Appointment.id == appointment_id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return _serialize_appointment(appt, include_patient_pii=True)


class ApprovePayload(BaseModel):
    specialist_id: Optional[str] = None
    admin_notes: Optional[str] = None


@router.post("/appointments/{appointment_id}/approve")
@router.put("/appointments/{appointment_id}/approve")
def approve_appointment(
    appointment_id: str,
    data: Optional[ApprovePayload] = Body(default=None),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Approve an appointment after re-validating slot availability."""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("pending", "rescheduled"):
        raise HTTPException(status_code=400, detail="Only pending or rescheduled appointments can be approved")

    target_specialist_id = (data.specialist_id if data and data.specialist_id else appt.specialist_id)

    # Re-validate slot conflict before approving
    if appointment_service.has_conflict(
        db=db,
        query_date=appt.appointment_date,
        query_time=appt.appointment_time,
        duration_minutes=appt.duration_minutes,
        specialist_id=target_specialist_id,
        exclude_appointment_id=appt.id,
        statuses=["approved"],
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot conflict: another approved appointment exists at this date/time.",
        )

    if data and data.specialist_id:
        spec = db.query(Specialist).filter(Specialist.id == data.specialist_id).first()
        if not spec:
            raise HTTPException(status_code=404, detail="Specialist not found")
        appt.specialist_id = data.specialist_id

    appt.status = "approved"
    if data and data.admin_notes is not None:
        appt.admin_notes = data.admin_notes
    appt.approved_at = datetime.now(timezone.utc)
    appt.approved_by = admin.id

    _log_audit(db, admin.id, "approve_appointment", "appointment", appt.id, {"specialist_id": appt.specialist_id})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot conflict: another active appointment exists at this date/time.",
        )
    db.refresh(appt)

    patient = appt.patient
    patient_user = patient.user if patient else None
    patient_name = (patient.full_name or "Patient") if patient else "Patient"
    service_name = appt.service.name if appt.service else "Dental Service"
    spec_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
    patient_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)
    patient_mobile = (
        f"{patient_user.country_code} {patient_user.mobile_number}".strip()
        if patient_user and patient_user.mobile_number
        else ""
    )

    if patient_user:
        notification_service.notify_appointment_approved(
            db, patient_user.id, appt.id, str(appt.appointment_date), str(appt.appointment_time)
        )
        if patient_user.mobile_number:
            full_number = f"{patient_user.country_code.replace('+', '')}{patient_user.mobile_number}"
            whatsapp_service.send_appointment_approval(appt, patient_name, full_number, db=db)

    filepath = pdf_service.generate_confirmation(
        appointment=appt,
        patient_name=patient_name,
        service_name=service_name,
        specialist_name=spec_name,
        patient_dob=patient.dob if patient else None,
        patient_gender=patient.gender if patient else None,
        patient_mobile=patient_mobile,
        patient_email=patient_email,
        symptoms=appt.patient_notes,
    )
    if filepath:
        db.add(AppointmentDocument(appointment_id=appt.id, document_type="confirmation", file_path=filepath))
        db.commit()

    if patient_email:
        sent, err_msg = email_service.send_appointment_approval_email(
            to_email=patient_email,
            patient_name=patient_name,
            appointment_id=appt.id,
            service_name=service_name,
            doctor_name=spec_name,
            appt_date=appt.appointment_date.strftime("%d %B %Y"),
            appt_time=appt.appointment_time.strftime("%I:%M %p"),
            pdf_path=filepath or None,
        )
        appt.email_status = "sent" if sent else "failed"
        appt.email_error = err_msg
    else:
        appt.email_status = "skipped"
        appt.email_error = "No patient email on record."
    db.commit()

    db.refresh(appt)
    return _serialize_appointment(appt)


class RejectPayload(BaseModel):
    reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    admin_notes: Optional[str] = None


@router.post("/appointments/{appointment_id}/reject")
@router.put("/appointments/{appointment_id}/reject")
def reject_appointment(
    appointment_id: str,
    data: Optional[RejectPayload] = Body(default=None),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Reject an appointment."""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("pending", "approved", "rescheduled"):
        raise HTTPException(status_code=400, detail="Cannot reject an appointment in this state")

    reason_text = ""
    if data:
        reason_text = data.rejection_reason or data.reason or ""
        if data.admin_notes is not None:
            appt.admin_notes = data.admin_notes

    appt.status = "rejected"
    appt.rejection_reason = reason_text or "Requested slot is unavailable"
    _log_audit(db, admin.id, "reject_appointment", "appointment", appt.id, {"reason": appt.rejection_reason})
    db.commit()
    db.refresh(appt)

    patient = appt.patient
    patient_user = patient.user if patient else None
    patient_name = (patient.full_name or "Patient") if patient else "Patient"
    service_name = appt.service.name if appt.service else "Dental Service"
    spec_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
    patient_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)

    if patient_user:
        notification_service.notify_appointment_rejected(db, patient_user.id, appt.id, appt.rejection_reason)
        if patient_user.mobile_number:
            full_number = f"{patient_user.country_code.replace('+', '')}{patient_user.mobile_number}"
            whatsapp_service.send_appointment_rejection(appt, patient_name, full_number, appt.rejection_reason, db=db)

    filepath = pdf_service.generate_rejection(appt, patient_name, service_name, appt.rejection_reason)
    if filepath:
        db.add(AppointmentDocument(appointment_id=appt.id, document_type="rejection", file_path=filepath))
        db.commit()

    if patient_email:
        sent, err_msg = email_service.send_appointment_rejection_email(
            to_email=patient_email,
            patient_name=patient_name,
            appointment_id=appt.id,
            service_name=service_name,
            doctor_name=spec_name,
            appt_date=appt.appointment_date.strftime("%d %B %Y"),
            appt_time=appt.appointment_time.strftime("%I:%M %p"),
            reason=appt.rejection_reason,
            pdf_path=filepath or None,
        )
        appt.email_status = "sent" if sent else "failed"
        appt.email_error = err_msg
    else:
        appt.email_status = "skipped"
        appt.email_error = "No patient email on record."
    db.commit()

    db.refresh(appt)
    return _serialize_appointment(appt)


class ReschedulePayload(BaseModel):
    new_date: Optional[date] = None
    new_time: Optional[time] = None
    appointment_date: Optional[date] = None
    appointment_time: Optional[time] = None
    reason: Optional[str] = None
    admin_notes: Optional[str] = None


@router.post("/appointments/{appointment_id}/reschedule")
@router.put("/appointments/{appointment_id}/reschedule")
def reschedule_appointment(
    appointment_id: str,
    data: ReschedulePayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Reschedule an appointment to a new date/time."""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("pending", "approved", "rescheduled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reschedule an appointment with status '{appt.status}'",
        )

    target_date = data.new_date or data.appointment_date
    target_time = data.new_time or data.appointment_time
    if not target_date or not target_time:
        raise HTTPException(status_code=400, detail="New date and time are required")

    target_time = target_time.replace(second=0, microsecond=0)
    if appointment_service.has_conflict(
        db=db,
        query_date=target_date,
        query_time=target_time,
        duration_minutes=appt.duration_minutes,
        specialist_id=appt.specialist_id,
        exclude_appointment_id=appt.id,
    ):
        raise HTTPException(status_code=409, detail="Target slot already has a conflicting appointment.")

    old_date_obj = appt.appointment_date
    old_time_obj = appt.appointment_time
    old_date = old_date_obj.strftime("%d %B %Y")
    old_time = old_time_obj.strftime("%I:%M %p")

    appt.appointment_date = target_date
    appt.appointment_time = target_time
    appt.status = "rescheduled"
    appt.admin_notes = data.admin_notes or data.reason or appt.admin_notes
    _log_audit(
        db,
        admin.id,
        "reschedule_appointment",
        "appointment",
        appt.id,
        {"old_date": str(old_date_obj), "old_time": str(old_time_obj), "new_date": target_date, "new_time": target_time},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Target slot already has a conflicting appointment.",
        )
    db.refresh(appt)

    patient = appt.patient
    patient_user = patient.user if patient else None
    patient_name = (patient.full_name or "Patient") if patient else "Patient"
    service_name = appt.service.name if appt.service else "Dental Service"
    spec_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
    patient_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)

    if patient_user:
        notification_service.notify_appointment_rescheduled(
            db, patient_user.id, appt.id, str(target_date), str(target_time)
        )
        if patient_user.mobile_number:
            full_number = f"{patient_user.country_code.replace('+', '')}{patient_user.mobile_number}"
            whatsapp_service.send_appointment_reschedule(appt, patient_name, full_number, str(old_date_obj), str(old_time_obj), db=db)

    filepath = pdf_service.generate_reschedule(appt, patient_name, service_name, old_date, old_time)
    if filepath:
        db.add(AppointmentDocument(appointment_id=appt.id, document_type="reschedule", file_path=filepath))
        db.commit()

    if patient_email:
        sent, err_msg = email_service.send_appointment_reschedule_email(
            to_email=patient_email,
            patient_name=patient_name,
            appointment_id=appt.id,
            service_name=service_name,
            doctor_name=spec_name,
            old_date=old_date,
            old_time=old_time,
            new_date=appt.appointment_date.strftime("%d %B %Y"),
            new_time=appt.appointment_time.strftime("%I:%M %p"),
            reason=data.reason or data.admin_notes,
            pdf_path=filepath or None,
        )
        appt.email_status = "sent" if sent else "failed"
        appt.email_error = err_msg
    else:
        appt.email_status = "skipped"
        appt.email_error = "No patient email on record."
    db.commit()

    db.refresh(appt)
    return _serialize_appointment(appt)


@router.post("/appointments/{appointment_id}/complete")
@router.put("/appointments/{appointment_id}/complete")
def complete_appointment(
    appointment_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("approved", "rescheduled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot mark an appointment with status '{appt.status}' as completed",
        )
    appt.status = "completed"
    _log_audit(db, admin.id, "complete_appointment", "appointment", appt.id, {})
    db.commit()
    return {"message": "Appointment marked as completed", "status": "completed"}


@router.post("/appointments/{appointment_id}/no-show")
@router.put("/appointments/{appointment_id}/no-show")
def no_show_appointment(
    appointment_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("approved", "rescheduled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot mark an appointment with status '{appt.status}' as no-show",
        )
    appt.status = "no_show"
    _log_audit(db, admin.id, "no_show_appointment", "appointment", appt.id, {})
    db.commit()
    return {"message": "Appointment marked as no-show", "status": "no_show"}


@router.post("/appointments/{appointment_id}/cancel")
@router.put("/appointments/{appointment_id}/cancel")
def admin_cancel_appointment(
    appointment_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status == "cancelled":
        return {"message": "Appointment already cancelled", "status": "cancelled"}
    if appt.status not in ("pending", "approved", "rescheduled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel an appointment with status '{appt.status}'",
        )

    appt.status = "cancelled"
    _log_audit(db, admin.id, "cancel_appointment", "appointment", appt.id, {})
    db.commit()

    patient = appt.patient
    patient_user = patient.user if patient else None
    if patient_user:
        try:
            notification_service.notify_appointment_cancelled(
                db,
                patient_user.id,
                appt.id,
                str(appt.appointment_date),
                str(appt.appointment_time),
            )
        except Exception as exc:
            db.rollback()
            logger.warning("Failed to create cancellation notification for appt=%s: %s", appt.id, type(exc).__name__)

    patient_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)
    if patient_email:
        patient_name = (patient.full_name or "Patient") if patient else "Patient"
        service_name = appt.service.name if appt.service else "Dental Service"
        spec_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
        sent, err_msg = email_service.send_appointment_cancellation_email(
            to_email=patient_email,
            patient_name=patient_name,
            appointment_id=appt.id,
            service_name=service_name,
            doctor_name=spec_name,
            appt_date=appt.appointment_date.strftime("%d %B %Y"),
            appt_time=appt.appointment_time.strftime("%I:%M %p"),
            cancelled_by="clinic",
        )
        appt.email_status = "sent" if sent else "failed"
        appt.email_error = err_msg
        db.commit()

    return {"message": "Appointment cancelled", "status": "cancelled"}


@router.post("/appointments/{appointment_id}/retry-notification")
def retry_appointment_notification(
    appointment_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    patient = appt.patient
    patient_user = patient.user if patient else None
    if not patient_user:
        raise HTTPException(status_code=400, detail="Patient contact not found")

    patient_name = (patient.full_name or "Patient") if patient else "Patient"
    full_number = f"{patient_user.country_code.replace('+', '')}{patient_user.mobile_number}"

    if appt.status == "approved":
        ok = whatsapp_service.send_appointment_approval(appt, patient_name, full_number, db=db)
    elif appt.status == "rejected":
        ok = whatsapp_service.send_appointment_rejection(
            appt, patient_name, full_number, appt.rejection_reason or "", db=db
        )
    elif appt.status == "rescheduled":
        ok = whatsapp_service.send_appointment_reschedule(
            appt, patient_name, full_number, str(appt.appointment_date), str(appt.appointment_time), db=db
        )
    else:
        ok = whatsapp_service.send_appointment_approval(appt, patient_name, full_number, db=db)

    _log_audit(db, admin.id, "retry_notification", "appointment", appt.id, {"success": ok})
    db.commit()
    return {"message": "Notification retry processed", "success": ok}


@router.post("/appointments/{appointment_id}/resend-confirmation-email")
def resend_confirmation_email(
    appointment_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Regenerate confirmation PDF if missing and resend confirmation email to patient."""
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("pending", "approved"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Resend confirmation email is only supported for pending or approved appointments "
                f"(current status: '{appt.status}')."
            ),
        )

    patient = appt.patient
    patient_user = patient.user if patient else None
    to_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)
    if not to_email:
        raise HTTPException(status_code=400, detail="Patient does not have an email address on record")

    patient_name = (patient.full_name if patient and patient.full_name else None) or to_email
    service_name = appt.service.name if appt.service else "Dental Consultation"
    doctor_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
    patient_mobile = (
        f"{patient_user.country_code} {patient_user.mobile_number}".strip()
        if patient_user and patient_user.mobile_number
        else ""
    )

    doc = (
        db.query(AppointmentDocument)
        .filter(
            AppointmentDocument.appointment_id == appt.id,
            AppointmentDocument.document_type == "confirmation",
        )
        .order_by(AppointmentDocument.generated_at.desc())
        .first()
    )
    pdf_path = doc.file_path if doc and doc.file_path and Path(doc.file_path).exists() else ""
    if not pdf_path:
        pdf_path = pdf_service.generate_confirmation(
            appointment=appt,
            patient_name=patient_name,
            service_name=service_name,
            specialist_name=doctor_name,
            patient_dob=patient.dob if patient else None,
            patient_gender=patient.gender if patient else None,
            patient_mobile=patient_mobile,
            patient_email=to_email,
            symptoms=appt.patient_notes,
        )
        if pdf_path:
            db.add(AppointmentDocument(appointment_id=appt.id, document_type="confirmation", file_path=pdf_path))
            db.commit()

    sent, err_msg = email_service.send_appointment_confirmation_email(
        to_email=to_email,
        patient_name=patient_name,
        appointment_id=appt.id,
        service_name=service_name,
        doctor_name=doctor_name,
        appt_date=appt.appointment_date.strftime("%d %B %Y"),
        appt_time=appt.appointment_time.strftime("%I:%M %p"),
        pdf_path=pdf_path or None,
        is_pending=(appt.status == "pending"),
    )
    appt.email_status = "sent" if sent else "failed"
    appt.email_error = err_msg
    _log_audit(db, admin.id, "resend_confirmation_email", "appointment", appt.id, {"success": sent})
    db.commit()
    return {"message": "Confirmation email processed", "success": sent, "email_status": appt.email_status}


# ---------------- Patients ----------------

@router.get("/patients")
def list_patients(
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = (
        db.query(User)
        .outerjoin(PatientProfile, PatientProfile.user_id == User.id)
        .options(joinedload(User.patient_profile))
        .filter(User.role == "patient")
    )
    if search and search.strip():
        q = f"%{search.strip()}%"
        query = query.filter(
            or_(
                PatientProfile.full_name.ilike(q),
                User.mobile_number.ilike(q),
                PatientProfile.email.ilike(q),
            )
        )

    total = query.count()
    pages = max(1, math.ceil(total / size))
    users = (
        query.order_by(User.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    items = []
    for u in users:
        p = u.patient_profile
        items.append(
            {
                "id": p.id if p else u.id,
                "user_id": u.id,
                "full_name": p.full_name if p and p.full_name else "Unnamed Patient",
                "email": p.email if p else None,
                "mobile_number": f"{u.country_code}{u.mobile_number}",
                "gender": p.gender if p else None,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
        )

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
        "pages": pages,
    }


@router.get("/patients/{patient_id}")
def get_patient_detail(
    patient_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    p = db.query(PatientProfile).filter((PatientProfile.id == patient_id) | (PatientProfile.user_id == patient_id)).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    u = p.user
    return {
        "id": p.id,
        "user_id": p.user_id,
        "full_name": p.full_name or "Unnamed Patient",
        "email": p.email,
        "mobile_number": f"{u.country_code}{u.mobile_number}" if u else "",
        "dob": str(p.dob) if p.dob else None,
        "gender": p.gender,
        "address": p.address,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("/patients/{patient_id}/appointments")
def get_patient_appointments(
    patient_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    p = db.query(PatientProfile).filter((PatientProfile.id == patient_id) | (PatientProfile.user_id == patient_id)).first()
    if not p:
        return []
    appts = (
        db.query(Appointment)
        .options(
            joinedload(Appointment.patient).joinedload(PatientProfile.user),
            joinedload(Appointment.specialist),
            joinedload(Appointment.service),
        )
        .filter(Appointment.patient_id == p.id)
        .order_by(Appointment.appointment_date.desc())
        .all()
    )
    return [_serialize_appointment(a) for a in appts]


# ---------------- Specialists CRUD ----------------

class SpecialistPayload(BaseModel):
    full_name: str
    specialty: str
    experience_years: int = 0
    description: Optional[str] = None
    photo_url: Optional[str] = None
    is_available: bool = True
    service_ids: Optional[List[str]] = None


@router.post("/specialists", status_code=status.HTTP_201_CREATED)
def create_specialist(
    data: SpecialistPayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    spec = Specialist(
        full_name=data.full_name,
        specialty=data.specialty,
        experience_years=data.experience_years,
        description=data.description,
        photo_url=data.photo_url,
        is_available=data.is_available,
    )
    if data.service_ids:
        spec.services = db.query(DentalService).filter(DentalService.id.in_(data.service_ids)).all()
    db.add(spec)
    _log_audit(db, admin.id, "create_specialist", "specialist", spec.id or "", {"name": data.full_name})
    db.commit()
    db.refresh(spec)
    return spec


@router.put("/specialists/{specialist_id}")
def update_specialist(
    specialist_id: str,
    data: SpecialistPayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    spec = db.query(Specialist).filter(Specialist.id == specialist_id).first()
    if not spec:
        raise HTTPException(status_code=404, detail="Specialist not found")
    spec.full_name = data.full_name
    spec.specialty = data.specialty
    spec.experience_years = data.experience_years
    spec.description = data.description
    spec.photo_url = data.photo_url
    spec.is_available = data.is_available
    if data.service_ids is not None:
        spec.services = db.query(DentalService).filter(DentalService.id.in_(data.service_ids)).all()
    _log_audit(db, admin.id, "update_specialist", "specialist", spec.id, {"name": data.full_name})
    db.commit()
    db.refresh(spec)
    return spec


@router.patch("/specialists/{specialist_id}/toggle-availability")
def toggle_specialist_availability(
    specialist_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    spec = db.query(Specialist).filter(Specialist.id == specialist_id).first()
    if not spec:
        raise HTTPException(status_code=404, detail="Specialist not found")
    spec.is_available = not spec.is_available
    db.commit()
    db.refresh(spec)
    return spec


@router.delete("/specialists/{specialist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_specialist(
    specialist_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    spec = db.query(Specialist).filter(Specialist.id == specialist_id).first()
    if not spec:
        raise HTTPException(status_code=404, detail="Specialist not found")
    _log_audit(db, admin.id, "delete_specialist", "specialist", spec.id, {})
    db.delete(spec)
    db.commit()
    return None


# ---------------- Services CRUD ----------------

class ServicePayload(BaseModel):
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    estimated_duration_minutes: int = 30
    price: Optional[float] = None
    is_available: bool = True


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(
    data: ServicePayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    svc = DentalService(**data.model_dump())
    db.add(svc)
    db.commit()
    db.refresh(svc)
    _log_audit(db, admin.id, "create_service", "service", svc.id, {"name": svc.name})
    db.commit()
    return svc


@router.put("/services/{service_id}")
def update_service(
    service_id: str,
    data: ServicePayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    svc = db.query(DentalService).filter(DentalService.id == service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    for k, v in data.model_dump().items():
        setattr(svc, k, v)
    _log_audit(db, admin.id, "update_service", "service", svc.id, {"name": svc.name})
    db.commit()
    db.refresh(svc)
    return svc


@router.patch("/services/{service_id}/toggle-availability")
def toggle_service_availability(
    service_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    svc = db.query(DentalService).filter(DentalService.id == service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    svc.is_available = not svc.is_available
    db.commit()
    db.refresh(svc)
    return svc


@router.delete("/services/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    svc = db.query(DentalService).filter(DentalService.id == service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    db.delete(svc)
    db.commit()
    return None


# ---------------- Activities CRUD ----------------

class ActivityPayload(BaseModel):
    title: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    activity_date: Optional[date] = None
    is_published: bool = True


@router.get("/activities")
def admin_list_activities(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return db.query(ClinicActivity).order_by(ClinicActivity.created_at.desc()).all()


@router.post("/activities", status_code=status.HTTP_201_CREATED)
def create_activity(
    data: ActivityPayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = ClinicActivity(**data.model_dump(), created_by=admin.id)
    db.add(act)
    db.commit()
    db.refresh(act)
    return act


@router.put("/activities/{activity_id}")
def update_activity(
    activity_id: str,
    data: ActivityPayload,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.query(ClinicActivity).filter(ClinicActivity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    for k, v in data.model_dump().items():
        setattr(act, k, v)
    db.commit()
    db.refresh(act)
    return act


@router.delete("/activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    activity_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    act = db.query(ClinicActivity).filter(ClinicActivity.id == activity_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    db.delete(act)
    db.commit()
    return None


# ---------------- Schedules & Blocked Dates ----------------

class ScheduleItem(BaseModel):
    id: Optional[str] = None
    day_of_week: int
    is_open: bool = True
    morning_start: Optional[time] = None
    morning_end: Optional[time] = None
    evening_start: Optional[time] = None
    evening_end: Optional[time] = None
    slot_duration_minutes: int = 30


class ScheduleBulkUpdate(BaseModel):
    schedules: List[ScheduleItem]


@router.put("/schedules/clinic")
def update_clinic_schedules(
    payload: ScheduleBulkUpdate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    for item in payload.schedules:
        row = db.query(ClinicSchedule).filter(ClinicSchedule.day_of_week == item.day_of_week).first()
        if not row:
            row = ClinicSchedule(day_of_week=item.day_of_week)
            db.add(row)
        row.is_open = item.is_open
        row.morning_start = item.morning_start
        row.morning_end = item.morning_end
        row.evening_start = item.evening_start
        row.evening_end = item.evening_end
        row.slot_duration_minutes = item.slot_duration_minutes
    _log_audit(db, admin.id, "update_clinic_schedule", "schedule", "weekly", {})
    db.commit()
    return db.query(ClinicSchedule).order_by(ClinicSchedule.day_of_week).all()


@router.get("/schedules/blocked-dates")
def list_blocked_dates(
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return db.query(BlockedDate).order_by(BlockedDate.blocked_date).all()


class BlockedDateCreatePayload(BaseModel):
    blocked_date: date
    reason: Optional[str] = None


@router.post("/schedules/blocked-dates", status_code=status.HTTP_201_CREATED)
def add_blocked_date(
    payload: BlockedDateCreatePayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(BlockedDate).filter(BlockedDate.blocked_date == payload.blocked_date).first()
    if existing:
        raise HTTPException(status_code=400, detail="This date is already blocked")
    b = BlockedDate(blocked_date=payload.blocked_date, reason=payload.reason, created_by=admin.id)
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


@router.delete("/schedules/blocked-dates/{blocked_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_blocked_date(
    blocked_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    b = db.query(BlockedDate).filter(BlockedDate.id == blocked_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Blocked date not found")
    db.delete(b)
    db.commit()
    return None


@router.get("/specialists/{specialist_id}/availability")
def get_doctor_availability(
    specialist_id: str,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return (
        db.query(DoctorAvailability)
        .filter(DoctorAvailability.specialist_id == specialist_id)
        .order_by(DoctorAvailability.day_of_week)
        .all()
    )


class DoctorAvailabilityItem(BaseModel):
    day_of_week: int
    is_available: bool = True
    custom_start: Optional[time] = None
    custom_end: Optional[time] = None


class DoctorAvailabilityBulk(BaseModel):
    availabilities: List[DoctorAvailabilityItem]


@router.put("/specialists/{specialist_id}/availability")
def update_doctor_availability(
    specialist_id: str,
    payload: DoctorAvailabilityBulk,
    _: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    db.query(DoctorAvailability).filter(DoctorAvailability.specialist_id == specialist_id).delete()
    for item in payload.availabilities:
        db.add(
            DoctorAvailability(
                specialist_id=specialist_id,
                day_of_week=item.day_of_week,
                is_available=item.is_available,
                custom_start=item.custom_start,
                custom_end=item.custom_end,
            )
        )
    db.commit()
    return {"message": "Availability updated"}


# ---------------- Clinic Settings ----------------

class ClinicSettingsPayload(BaseModel):
    clinic_name: str = "AMJ Dental Care"
    address: Optional[str] = None
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    email: Optional[str] = None
    google_maps_url: Optional[str] = None
    maps_url: Optional[str] = None
    emergency_contact: Optional[str] = None


@router.put("/settings/clinic")
def update_clinic_settings(
    payload: ClinicSettingsPayload,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    s = db.query(ClinicSettings).first()
    if not s:
        s = ClinicSettings()
        db.add(s)
    s.clinic_name = payload.clinic_name
    s.address = payload.address
    s.phone = payload.phone
    s.whatsapp_number = payload.whatsapp_number
    s.email = payload.email
    s.google_maps_url = payload.google_maps_url or payload.maps_url
    s.emergency_contact = payload.emergency_contact
    _log_audit(db, admin.id, "update_clinic_settings", "settings", "clinic", {})
    db.commit()
    db.refresh(s)
    return s


# ---------------- Admin Notifications ----------------

@router.get("/notifications")
def list_admin_notifications(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.user_id == admin.id).order_by(Notification.created_at.desc())
    total = query.count()
    pages = max(1, math.ceil(total / size))
    items = query.offset((page - 1) * size).limit(size).all()
    return {
        "items": [
            {
                "id": n.id,
                "user_id": n.user_id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "related_appointment_id": n.related_appointment_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
        "total": total,
        "page": page,
        "size": size,
        "pages": pages,
    }


@router.get("/notifications/unread-count")
def get_admin_unread_count(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    count = (
        db.query(Notification)
        .filter(Notification.user_id == admin.id, Notification.is_read == False)
        .count()
    )
    return {"count": count}


@router.patch("/notifications/{notification_id}/read")
@router.put("/notifications/{notification_id}/read")
def mark_admin_notification_read(
    notification_id: str,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == admin.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"message": "Marked as read"}


@router.patch("/notifications/read-all")
@router.put("/notifications/read-all")
def mark_all_admin_notifications_read(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == admin.id, Notification.is_read == False
    ).update({"is_read": True})
    db.commit()
    return {"message": "All marked as read"}
