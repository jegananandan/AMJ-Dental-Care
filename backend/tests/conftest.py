import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Use an isolated temporary SQLite DB for tests
_test_db_fd, _test_db_path = tempfile.mkstemp(suffix=".db")
os.close(_test_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_path}"
os.environ["DEV_MODE"] = "true"

from app.database.database import Base, get_db  # noqa: E402
from app.database.init_db import seed_data  # noqa: E402
from app.main import app  # noqa: E402
from sqlalchemy import text  # noqa: E402

engine = create_engine(
    f"sqlite:///{_test_db_path}", connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_active_appointment_slot "
                "ON appointments (appointment_date, appointment_time, COALESCE(specialist_id, '__unassigned__')) "
                "WHERE status IN ('pending', 'approved', 'rescheduled')"
            )
        )
    db = TestingSessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    try:
        os.remove(_test_db_path)
    except OSError:
        pass


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
