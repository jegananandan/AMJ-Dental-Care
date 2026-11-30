from datetime import date
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, is_admin_token_version_valid
from app.core.security import create_pdf_download_token, decode_token
from app.core.ws import ws_manager
from app.database.database import get_db
from app.models.appointment import Appointment, AppointmentDocument
from app.models.notification import Notification
from app.models.patient import PatientProfile
from app.models.service import DentalService
from app.models.specialist import Specialist
from app.models.user import User
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentDetailResponse,
    AppointmentResponse,
    TimeSlot,
)
from app.services.appointment_service import appointment_service
from app.services.email_service import email_service
from app.services.notification_service import notification_service
from app.services.pdf_service import pdf_service
from app.services.whatsapp_service import whatsapp_service

router = APIRouter(prefix="/appointments", tags=["Appointments"])


def _get_patient_profile(user: User, db: Session) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        profile = PatientProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/slots", response_model=List[TimeSlot])
def get_slots(
    appointment_date: date = Query(...),
    service_id: str = Query(...),
    specialist_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Get available time slots for a given date and service."""
    return appointment_service.get_available_slots(db, appointment_date, service_id, specialist_id)


@router.get("", response_model=List[AppointmentDetailResponse])
def list_appointments(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List current patient's appointments."""
    profile = _get_patient_profile(current_user, db)
    query = db.query(Appointment).filter(Appointment.patient_id == profile.id)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    appointments = query.order_by(
        Appointment.appointment_date.desc(), Appointment.appointment_time.desc()
    ).all()

    result = []
    for appt in appointments:
        d = AppointmentDetailResponse.model_validate(appt)
        d.specialist_name = appt.specialist.full_name if appt.specialist else None
        d.service_name = appt.service.name if appt.service else None
        d.patient_name = profile.full_name
        result.append(d)
    return result


@router.post("", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    data: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new appointment request with full server-side validation."""
    profile = _get_patient_profile(current_user, db)

    service = (
        db.query(DentalService)
        .filter(DentalService.id == data.service_id, DentalService.is_available == True)
        .first()
    )
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or unavailable")

    if data.specialist_id:
        specialist = (
            db.query(Specialist)
            .filter(Specialist.id == data.specialist_id, Specialist.is_available == True)
            .first()
        )
        if not specialist:
            raise HTTPException(status_code=404, detail="Specialist not found or unavailable")

    # Server-side validation: past dates/times, clinic hours, blocked dates, double-booking
    validation_error = appointment_service.validate_booking(
        db=db,
        query_date=data.appointment_date,
        query_time=data.appointment_time,
        duration_minutes=service.estimated_duration_minutes,
        specialist_id=data.specialist_id,
        patient_id=profile.id,
        service_id=data.service_id,
    )
    if validation_error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=validation_error)

    # Update existing patient profile & mobile if provided in booking form (no duplicate profiles)
    if data.patient_full_name:
        profile.full_name = data.patient_full_name.strip()
    if data.patient_dob:
        profile.dob = data.patient_dob
    if data.patient_gender:
        profile.gender = data.patient_gender.strip()
    if data.patient_mobile_number:
        cleaned_mobile = data.patient_mobile_number.strip()
        if cleaned_mobile:
            current_user.mobile_number = cleaned_mobile
    if current_user.email and not profile.email:
        profile.email = current_user.email

    t_norm = data.appointment_time.replace(second=0, microsecond=0)
    appointment = Appointment(
        patient_id=profile.id,
        specialist_id=data.specialist_id,
        service_id=data.service_id,
        appointment_date=data.appointment_date,
        appointment_time=t_norm,
        duration_minutes=service.estimated_duration_minutes,
        patient_notes=data.patient_notes,
        status="pending",
        email_status="pending",
    )
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This time slot is already booked. Please choose another slot.",
        )
    db.refresh(appointment)

    # Generate Confirmation PDF & send confirmation email gracefully (never fail/undo saved appointment)
    patient_email = current_user.email or profile.email
    patient_name = profile.full_name or patient_email or "Patient"
    specialist_obj = (
        db.query(Specialist).filter(Specialist.id == data.specialist_id).first()
        if data.specialist_id
        else None
    )
    doctor_name = specialist_obj.full_name if specialist_obj else "Dr. Jayasree"
    patient_mobile = (
        f"{current_user.country_code} {current_user.mobile_number}".strip()
        if current_user.mobile_number
        else ""
    )

    try:
        pdf_path = pdf_service.generate_confirmation(
            appointment=appointment,
            patient_name=patient_name,
            service_name=service.name,
            specialist_name=doctor_name,
            patient_dob=profile.dob,
            patient_age=data.patient_age,
            patient_gender=profile.gender,
            patient_mobile=patient_mobile,
            patient_email=patient_email,
            symptoms=data.patient_notes,
        )
        if pdf_path:
            db.add(
                AppointmentDocument(
                    appointment_id=appointment.id,
                    document_type="confirmation",
                    file_path=pdf_path,
                )
            )
            db.commit()

        if patient_email:
            sent, err_msg = email_service.send_appointment_confirmation_email(
                to_email=patient_email,
                patient_name=patient_name,
                appointment_id=appointment.id,
                service_name=service.name,
                doctor_name=doctor_name,
                appt_date=appointment.appointment_date.strftime("%d %B %Y"),
                appt_time=appointment.appointment_time.strftime("%I:%M %p"),
                pdf_path=pdf_path or None,
                is_pending=True,
            )
            appointment.email_status = "sent" if sent else "failed"
            appointment.email_error = err_msg
        else:
            appointment.email_status = "skipped"
            appointment.email_error = "No verified patient email address on record."
        db.commit()
        db.refresh(appointment)
    except Exception as exc:
        appointment.email_status = "failed"
        appointment.email_error = str(exc)
        db.commit()

    patient_label = profile.full_name or patient_email or f"{current_user.country_code}{current_user.mobile_number}"
    notification_service.notify_appointment_booked(db, current_user.id, appointment.id, service.name)

    # Notify all admin users in DB + WebSocket
    admins = db.query(User).filter(User.role == "admin").all()
    for adm in admins:
        db.add(
            Notification(
                user_id=adm.id,
                title="New Appointment Request",
                message=f"{patient_label} requested {service.name} on {data.appointment_date} at {t_norm.strftime('%H:%M')}.",
                type="new_appointment",
                related_appointment_id=appointment.id,
            )
        )
    db.commit()

    ws_manager.broadcast_sync(
        {
            "type": "new_appointment",
            "title": "New Appointment Request",
            "message": f"{patient_label} booked {service.name} on {data.appointment_date}",
            "appointment_id": appointment.id,
        }
    )

    whatsapp_service.notify_admin_new_booking(appointment, patient_label, service.name, db=db)

    return appointment


@router.get("/{appointment_id}", response_model=AppointmentDetailResponse)
def get_appointment(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific appointment by ID."""
    profile = _get_patient_profile(current_user, db)
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.patient_id == profile.id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    d = AppointmentDetailResponse.model_validate(appt)
    d.specialist_name = appt.specialist.full_name if appt.specialist else None
    d.service_name = appt.service.name if appt.service else None
    d.patient_name = profile.full_name
    return d


@router.post("/{appointment_id}/pdf-token")
def create_appointment_pdf_token(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Issue a short-lived (60s), scoped token for downloading a specific appointment PDF."""
    if current_user.role == "admin":
        appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    else:
        profile = _get_patient_profile(current_user, db)
        appt = (
            db.query(Appointment)
            .filter(Appointment.id == appointment_id, Appointment.patient_id == profile.id)
            .first()
        )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    token = create_pdf_download_token(current_user.id, appointment_id, ttl_seconds=60)
    return {"download_token": token, "expires_in_seconds": 60}


def _resolve_pdf_user(
    appointment_id: str,
    download_token: Optional[str],
    credentials: Optional[HTTPAuthorizationCredentials],
    db: Session,
) -> User:
    if download_token:
        try:
            payload = decode_token(download_token)
            if (
                payload.get("type") != "pdf_download"
                or payload.get("appt_id") != appointment_id
                or not payload.get("sub")
            ):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid PDF download token")
            user = db.query(User).filter(User.id == payload["sub"]).first()
            if not user:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
            return user
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Expired or invalid PDF download token")

    if credentials and credentials.credentials:
        try:
            payload = decode_token(credentials.credentials)
            if payload.get("type") != "access" or not payload.get("sub"):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
            user = db.query(User).filter(User.id == payload["sub"]).first()
            if not user or not is_admin_token_version_valid(db, user, payload):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
            return user
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


@router.get("/{appointment_id}/pdf")
def download_appointment_pdf(
    appointment_id: str,
    download_token: Optional[str] = Query(None),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db),
):
    """Download the latest PDF document for an appointment (supports Bearer JWT or scoped download_token)."""
    current_user = _resolve_pdf_user(appointment_id, download_token, credentials, db)

    if current_user.role == "admin":
        appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    else:
        profile = _get_patient_profile(current_user, db)
        appt = (
            db.query(Appointment)
            .filter(Appointment.id == appointment_id, Appointment.patient_id == profile.id)
            .first()
        )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    doc = (
        db.query(AppointmentDocument)
        .filter(AppointmentDocument.appointment_id == appointment_id)
        .order_by(AppointmentDocument.generated_at.desc())
        .first()
    )
    pdf_path = doc.file_path if doc and doc.file_path and Path(doc.file_path).exists() else ""

    # Regenerate PDF on demand if missing (e.g., after ephemeral cloud restart)
    if not pdf_path:
        patient = appt.patient
        patient_user = patient.user if patient else None
        patient_name = (patient.full_name if patient and patient.full_name else None) or "Patient"
        service_name = appt.service.name if appt.service else "Dental Consultation"
        doctor_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
        patient_email = (patient_user.email if patient_user else None) or (patient.email if patient else None)
        patient_mobile = (
            f"{patient_user.country_code} {patient_user.mobile_number}".strip()
            if patient_user and patient_user.mobile_number
            else ""
        )
        if appt.status == "rejected":
            pdf_path = pdf_service.generate_rejection(
                appt, patient_name, service_name, appt.rejection_reason or "Requested slot unavailable"
            )
            doc_type = "rejection"
        else:
            pdf_path = pdf_service.generate_confirmation(
                appointment=appt,
                patient_name=patient_name,
                service_name=service_name,
                specialist_name=doctor_name,
                patient_dob=patient.dob if patient else None,
                patient_gender=patient.gender if patient else None,
                patient_mobile=patient_mobile,
                patient_email=patient_email,
                symptoms=appt.patient_notes,
            )
            doc_type = "confirmation"
        if pdf_path:
            db.add(AppointmentDocument(appointment_id=appt.id, document_type=doc_type, file_path=pdf_path))
            db.commit()

    if not pdf_path or not Path(pdf_path).exists():
        raise HTTPException(status_code=404, detail="PDF document not available yet")

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=Path(pdf_path).name,
    )


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_appointment(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancel a pending or approved appointment."""
    profile = _get_patient_profile(current_user, db)
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.patient_id == profile.id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status not in ("pending", "approved", "rescheduled"):
        raise HTTPException(status_code=400, detail="Cannot cancel an appointment in this state")

    appt.status = "cancelled"
    db.commit()

    patient_email = current_user.email or profile.email
    if patient_email:
        try:
            patient_name = profile.full_name or patient_email or "Patient"
            service_name = appt.service.name if appt.service else "Dental Consultation"
            doctor_name = appt.specialist.full_name if appt.specialist else "Dr. Jayasree"
            sent, err_msg = email_service.send_appointment_cancellation_email(
                to_email=patient_email,
                patient_name=patient_name,
                appointment_id=appt.id,
                service_name=service_name,
                doctor_name=doctor_name,
                appt_date=appt.appointment_date.strftime("%d %B %Y"),
                appt_time=appt.appointment_time.strftime("%I:%M %p"),
                cancelled_by="patient",
            )
            appt.email_status = "sent" if sent else "failed"
            appt.email_error = err_msg
            db.commit()
        except Exception as exc:
            appt.email_status = "failed"
            appt.email_error = type(exc).__name__
            db.commit()

    admins = db.query(User).filter(User.role == "admin").all()
    for adm in admins:
        db.add(
            Notification(
                user_id=adm.id,
                title="Appointment Cancelled",
                message=f"Appointment {appt.id[:8]} was cancelled by patient.",
                type="appointment_cancelled",
                related_appointment_id=appt.id,
            )
        )
    db.commit()
    ws_manager.broadcast_sync(
        {
            "type": "appointment_cancelled",
            "title": "Appointment Cancelled",
            "appointment_id": appt.id,
        }
    )
    return None
