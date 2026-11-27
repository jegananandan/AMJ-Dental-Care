from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.activity import ClinicActivity
from app.schemas.activity import ActivityResponse

router = APIRouter(prefix="/activities", tags=["Activities"])


@router.get("", response_model=List[ActivityResponse])
def list_activities(db: Session = Depends(get_db)):
    """List all published clinic activities."""
    activities = (
        db.query(ClinicActivity)
        .filter(ClinicActivity.is_published == True)
        .order_by(ClinicActivity.activity_date.desc())
        .all()
    )
    return activities
