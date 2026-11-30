r"""Safe one-time Super Admin password reset script for AMJ Dental Care.

Run from the `backend/` directory against your Render PostgreSQL database:
    $env:DATABASE_URL="postgresql://..."   # Render External Database URL
    $env:ADMIN_EMAIL="admin@amjdentalcare.com"
    .\.venv\Scripts\python.exe scripts/reset_admin.py
"""

import getpass
import os
from pathlib import Path
import sys

# Ensure `app` package is importable when running as `python scripts/reset_admin.py`
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import hash_password
from app.models import Admin  # noqa: F401 (registers all models via app.models)


def _normalize_postgres_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def main() -> int:
    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_db_url:
        print("Error: DATABASE_URL environment variable is not set.")
        print("Set DATABASE_URL to your Render PostgreSQL External Database URL and try again.")
        return 1

    if raw_db_url.startswith("sqlite"):
        print("Error: DATABASE_URL points to SQLite. Set DATABASE_URL to your Render PostgreSQL URL.")
        return 1

    admin_email = (os.getenv("ADMIN_EMAIL") or settings.ADMIN_EMAIL).strip()
    if not admin_email:
        print("Error: ADMIN_EMAIL is not configured.")
        return 1

    db_url = _normalize_postgres_url(raw_db_url)
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = SessionLocal()
    try:
        admin = db.query(Admin).filter(Admin.email == admin_email).first()
        if not admin:
            print(f"No Admin account found with email '{admin_email}'.")
            print("Stopping safely without creating any new users or admins.")
            print("Check ADMIN_EMAIL in your Render environment variables and verify the database was seeded.")
            return 1

        print("Found Admin account:")
        print(f"  ID:          {admin.id}")
        print(f"  Full Name:   {admin.full_name}")
        print(f"  Email:       {admin.email}")
        print(f"  Super Admin: {admin.is_super_admin}")

        new_password = getpass.getpass("Enter new Super Admin password (min 8 chars): ")
        if len(new_password) < 8:
            print("Error: Password must be at least 8 characters long. Aborting.")
            return 1

        confirm_password = getpass.getpass("Confirm new Super Admin password: ")
        if new_password != confirm_password:
            print("Error: Passwords do not match. Aborting.")
            return 1

        confirmation = input("Type RESET to confirm updating this Super Admin password hash: ").strip()
        if confirmation != "RESET":
            print("Aborted. No changes were made.")
            return 0

        admin.password_hash = hash_password(new_password)
        db.commit()
        print("Success: Super Admin password hash updated. No other records were modified.")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"Error while resetting Super Admin password: {type(exc).__name__}")
        return 1
    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
