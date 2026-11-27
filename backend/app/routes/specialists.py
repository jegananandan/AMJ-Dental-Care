from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.specialist import Specialist
from app.schemas.specialist import SpecialistResponse

router = APIRouter(prefix="/specialists", tags=["Specialists"])


@router.get("", response_model=List[SpecialistResponse])
def list_specialists(
    available_only: bool = Query(True),
    db: Session = Depends(get_db),
):
    """List all specialists."""
    query = db.query(Specialist)
    if available_only:
        query = query.filter(Specialist.is_available == True)
    return query.order_by(Specialist.full_name).all()


@router.get("/{specialist_id}", response_model=SpecialistResponse)
def get_specialist(specialist_id: str, db: Session = Depends(get_db)):
    """Get a specific specialist."""
    spec = db.query(Specialist).filter(Specialist.id == specialist_id).first()
    if not spec:
        raise HTTPException(status_code=404, detail="Specialist not found")
    return spec
