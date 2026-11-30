from datetime import date, time
import logging

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.database.database import Base, SessionLocal, engine
from app.models import (
    Admin,
    ClinicActivity,
    ClinicSchedule,
    ClinicSettings,
    DentalService,
    Specialist,
    User,
)

logger = logging.getLogger(__name__)

SPECIALIST_SEED = [
    ("Dr. Jayasree", "General Dentist", 8, "Lead dental practitioner at AMJ Dental Care providing comprehensive consultations and treatments."),
]

SERVICES_SEED = [
    ("General Dental Consultation", "Complete oral examination, diagnosis, and personalized treatment plan.", 30),
    ("Teeth Cleaning", "Routine dental hygiene cleaning to remove plaque and surface stains.", 30),
    ("Scaling and Polishing", "Deep ultrasonic scaling and polishing for healthy gums.", 45),
    ("Root Canal Treatment", "Painless endodontic therapy to save infected or damaged teeth.", 60),
    ("Tooth Extraction", "Safe and gentle tooth removal under local anesthesia.", 30),
    ("Dental Filling", "Tooth-colored composite restoration for cavities.", 30),
    ("Braces Consultation", "Orthodontic evaluation for metal, ceramic, or clear aligners.", 30),
    ("Teeth Whitening", "Professional in-clinic whitening for a brighter smile.", 45),
    ("Dental Implants", "Permanent titanium implant consultation and placement planning.", 60),
    ("Crown and Bridge", "Custom-fitted dental crowns and bridges for damaged or missing teeth.", 45),
    ("Pediatric Dental Care", "Specialized preventive and restorative dental care for children.", 30),
    ("Gum Treatment", "Periodontal evaluation and treatment for bleeding or receding gums.", 45),
    ("Denture Consultation", "Complete or partial denture fitting and consultation.", 45),
    ("Cosmetic Dentistry", "Smile makeover consultation including veneers and bonding.", 45),
]


def seed_data(db: Session):
    # 1. Seed Super Admin
    admin_row = db.query(Admin).filter(Admin.email == settings.ADMIN_EMAIL).first()
    if not admin_row:
        admin_mobile = settings.ADMIN_MOBILE.replace("+", "")
        if admin_mobile.startswith("91") and len(admin_mobile) > 10:
            admin_mobile = admin_mobile[2:]
        user = db.query(User).filter(User.mobile_number == admin_mobile, User.role == "admin").first()
        if not user:
            user = User(
                mobile_number=admin_mobile,
                country_code="+91",
                is_verified=True,
                role="admin",
            )
            db.add(user)
            db.flush()
        admin_row = Admin(
            user_id=user.id,
            full_name=settings.ADMIN_NAME,
            email=settings.ADMIN_EMAIL,
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            is_super_admin=True,
        )
        db.add(admin_row)
        db.commit()
        logger.info("Seeded default admin account (%s)", settings.ADMIN_EMAIL)

    # 2. Seed 7-day Clinic Schedule (Mon-Sun: 9:00-12:00, 16:00-21:00, 30-min slots)
    if db.query(ClinicSchedule).count() == 0:
        for day in range(7):
            db.add(
                ClinicSchedule(
                    day_of_week=day,
                    is_open=True,
                    morning_start=time(9, 0),
                    morning_end=time(12, 0),
                    evening_start=time(16, 0),
                    evening_end=time(21, 0),
                    slot_duration_minutes=30,
                )
            )
        db.commit()

    # 3. Seed 14 Dental Services (no invented prices -> None = "Price available upon consultation.")
    if db.query(DentalService).count() == 0:
        for name, desc, dur in SERVICES_SEED:
            db.add(
                DentalService(
                    name=name,
                    description=desc,
                    estimated_duration_minutes=dur,
                    price=None,
                    is_available=True,
                )
            )
        db.commit()

    # 4. Seed 8 Specialist Placeholders
    if db.query(Specialist).count() == 0:
        all_services = db.query(DentalService).all()
        for full_name, specialty, exp, desc in SPECIALIST_SEED:
            spec = Specialist(
                full_name=full_name,
                specialty=specialty,
                experience_years=exp,
                description=desc,
                is_available=True,
            )
            spec.services = all_services
            db.add(spec)
        db.commit()

    # 5. Seed Clinic Settings
    if db.query(ClinicSettings).count() == 0:
        db.add(
            ClinicSettings(
                clinic_name="AMJ Dental Care",
                address="Configure clinic address in Admin Settings",
                phone="9080096453",
                whatsapp_number="919080096453",
                email="amjdentalcare@gmail.com",
                google_maps_url="",
                emergency_contact="9080096453",
                timezone="Asia/Kolkata",
            )
        )
        db.commit()

    # 6. Seed 2 Clinic Activities
    if db.query(ClinicActivity).count() == 0:
        db.add(
            ClinicActivity(
                title="Oral Hygiene & Preventive Checkup Awareness",
                description="Regular 6-month dental checkups help detect cavities and gum issues early. Book a consultation with our specialists.",
                activity_date=date.today(),
                is_published=True,
            )
        )
        db.add(
            ClinicActivity(
                title="Pediatric Smile Care Program",
                description="Helping children build healthy brushing habits in a calm, friendly clinic environment.",
                activity_date=date.today(),
                is_published=True,
            )
        )
        db.commit()


def _ensure_schema_updates():
    """Safely add new columns to existing tables without dropping any data."""
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    if "users" in tables:
        cols = {c["name"] for c in inspector.get_columns("users")}
        if "email" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(255)"))
                conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users(email)"))
            logger.info("Added email column to existing users table")
    if "admins" in tables:
        admin_cols = {c["name"] for c in inspector.get_columns("admins")}
        if "token_version" not in admin_cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE admins ADD COLUMN token_version INTEGER NOT NULL DEFAULT 1"))
            logger.info("Added token_version column to existing admins table")
    if "appointments" in tables:
        appt_cols = {c["name"] for c in inspector.get_columns("appointments")}
        with engine.begin() as conn:
            if "email_status" not in appt_cols:
                conn.execute(text("ALTER TABLE appointments ADD COLUMN email_status VARCHAR(20) DEFAULT 'pending'"))
            if "email_error" not in appt_cols:
                conn.execute(text("ALTER TABLE appointments ADD COLUMN email_error TEXT"))

            # Check for existing active slot duplicates before creating partial unique index
            dup_count = conn.execute(
                text(
                    "SELECT COUNT(*) FROM ("
                    "  SELECT appointment_date, appointment_time, COALESCE(specialist_id, '__unassigned__') "
                    "  FROM appointments "
                    "  WHERE status IN ('pending', 'approved', 'rescheduled') "
                    "  GROUP BY appointment_date, appointment_time, COALESCE(specialist_id, '__unassigned__') "
                    "  HAVING COUNT(*) > 1"
                    ") AS dups"
                )
            ).scalar()
            if dup_count and dup_count > 0:
                logger.warning(
                    "Detected %s conflicting active slot group(s); skipping uq_active_appointment_slot creation to preserve existing data.",
                    dup_count,
                )
            else:
                conn.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS uq_active_appointment_slot "
                        "ON appointments (appointment_date, appointment_time, COALESCE(specialist_id, '__unassigned__')) "
                        "WHERE status IN ('pending', 'approved', 'rescheduled')"
                    )
                )


def init_db():
    """Create all database tables, apply safe schema updates, and seed initial data."""
    Base.metadata.create_all(bind=engine)
    _ensure_schema_updates()
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()
