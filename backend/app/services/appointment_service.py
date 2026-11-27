from datetime import date, datetime, time, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.schedule import BlockedDate, ClinicSchedule, DoctorAvailability
from app.schemas.appointment import TimeSlot
from app.utils.timezone import now_ist, today_ist


class AppointmentService:
    def _generate_time_slots(self, start: time, end: time, duration_minutes: int) -> List[time]:
        """Generate list of time slots between start and end."""
        slots = []
        current = datetime.combine(date.today(), start)
        end_dt = datetime.combine(date.today(), end)
        delta = timedelta(minutes=duration_minutes)

        while current + delta <= end_dt or current < end_dt:
            if current + delta > end_dt:
                break
            slots.append(current.time())
            current += delta

        return slots

    def _get_session_slots_for_day(
        self,
        db: Session,
        query_date: date,
        specialist_id: Optional[str] = None,
    ) -> List[time]:
        day_of_week = query_date.weekday()
        schedule = (
            db.query(ClinicSchedule)
            .filter(ClinicSchedule.day_of_week == day_of_week)
            .first()
        )
        if not schedule or not schedule.is_open:
            return []

        is_blocked = (
            db.query(BlockedDate).filter(BlockedDate.blocked_date == query_date).first()
        )
        if is_blocked:
            return []

        slot_dur = schedule.slot_duration_minutes or 30
        all_slots: list[time] = []
        if schedule.morning_start and schedule.morning_end:
            all_slots.extend(
                self._generate_time_slots(schedule.morning_start, schedule.morning_end, slot_dur)
            )
        if schedule.evening_start and schedule.evening_end:
            all_slots.extend(
                self._generate_time_slots(schedule.evening_start, schedule.evening_end, slot_dur)
            )

        if specialist_id:
            doc_avail = (
                db.query(DoctorAvailability)
                .filter(
                    DoctorAvailability.specialist_id == specialist_id,
                    DoctorAvailability.day_of_week == day_of_week,
                )
                .first()
            )
            if doc_avail:
                if not doc_avail.is_available:
                    return []
                if doc_avail.custom_start and doc_avail.custom_end:
                    all_slots = [
                        s for s in all_slots
                        if doc_avail.custom_start <= s < doc_avail.custom_end
                    ]

        return all_slots

    def get_available_slots(
        self,
        db: Session,
        query_date: date,
        service_id: str,
        specialist_id: Optional[str] = None,
    ) -> List[TimeSlot]:
        """Generate available time slots for a given date in IST."""
        current_ist = now_ist()
        if query_date < current_ist.date():
            return []

        all_slots = self._get_session_slots_for_day(db, query_date, specialist_id)
        if not all_slots:
            return []

        # Booked appointments for that date
        query = db.query(Appointment).filter(
            Appointment.appointment_date == query_date,
            Appointment.status.in_(["pending", "approved", "rescheduled"]),
        )
        if specialist_id:
            query = query.filter(Appointment.specialist_id == specialist_id)

        booked = query.all()
        booked_times = {appt.appointment_time.replace(second=0, microsecond=0) for appt in booked}

        current_time_ist = current_ist.time()
        is_today = query_date == current_ist.date()

        result: List[TimeSlot] = []
        for t in all_slots:
            t_norm = t.replace(second=0, microsecond=0)
            if is_today and t_norm <= current_time_ist:
                continue
            result.append(
                TimeSlot(
                    time=t_norm.strftime("%H:%M"),
                    is_available=t_norm not in booked_times,
                )
            )
        return result

    def has_conflict(
        self,
        db: Session,
        query_date: date,
        query_time: time,
        duration_minutes: int,
        specialist_id: Optional[str],
        exclude_appointment_id: Optional[str] = None,
        statuses: Optional[List[str]] = None,
    ) -> bool:
        """Check if there is a conflicting appointment."""
        t_norm = query_time.replace(second=0, microsecond=0)
        target_statuses = statuses or ["pending", "approved", "rescheduled"]
        query = db.query(Appointment).filter(
            Appointment.appointment_date == query_date,
            Appointment.appointment_time == t_norm,
            Appointment.status.in_(target_statuses),
        )
        if specialist_id:
            query = query.filter(Appointment.specialist_id == specialist_id)
        if exclude_appointment_id:
            query = query.filter(Appointment.id != exclude_appointment_id)
        return query.first() is not None

    def validate_booking(
        self,
        db: Session,
        query_date: date,
        query_time: time,
        duration_minutes: int,
        specialist_id: Optional[str],
        patient_id: Optional[str] = None,
        service_id: Optional[str] = None,
    ) -> Optional[str]:
        """Validate booking rules. Returns error message string or None if valid."""
        current_ist = now_ist()
        t_norm = query_time.replace(second=0, microsecond=0)

        # 1. Prevent past dates
        if query_date < current_ist.date():
            return "Cannot book an appointment in the past."

        # 2. Prevent past times today
        if query_date == current_ist.date() and t_norm <= current_ist.time():
            return "Cannot book a time slot that has already passed."

        # 3. Check clinic schedule & blocked dates
        day_of_week = query_date.weekday()
        schedule = (
            db.query(ClinicSchedule)
            .filter(ClinicSchedule.day_of_week == day_of_week)
            .first()
        )
        if not schedule or not schedule.is_open:
            return "The clinic is closed on the selected day."

        blocked = (
            db.query(BlockedDate).filter(BlockedDate.blocked_date == query_date).first()
        )
        if blocked:
            reason_txt = f" ({blocked.reason})" if blocked.reason else ""
            return f"The clinic is closed on {query_date}{reason_txt}."

        # 4. Validate slot is within clinic working hours
        valid_slots = self._get_session_slots_for_day(db, query_date, specialist_id)
        valid_times = {s.replace(second=0, microsecond=0) for s in valid_slots}
        if t_norm not in valid_times:
            return "Selected time is outside clinic working hours or unavailable."

        # 5. Prevent duplicate submission by the same patient
        if patient_id and service_id:
            dup = (
                db.query(Appointment)
                .filter(
                    Appointment.patient_id == patient_id,
                    Appointment.service_id == service_id,
                    Appointment.appointment_date == query_date,
                    Appointment.appointment_time == t_norm,
                    Appointment.status.in_(["pending", "approved", "rescheduled"]),
                )
                .first()
            )
            if dup:
                return "You have already submitted an appointment request for this slot."

        # 6. Prevent double booking for specialist (or slot if no specialist specified)
        if self.has_conflict(db, query_date, t_norm, duration_minutes, specialist_id):
            return "This time slot is already booked. Please choose another slot."

        return None


appointment_service = AppointmentService()
