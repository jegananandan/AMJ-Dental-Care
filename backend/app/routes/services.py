from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.service import DentalService
from app.schemas.service import ServiceResponse

router = APIRouter(prefix="/services", tags=["Services"])


@router.get("", response_model=List[ServiceResponse])
def list_services(
    available_only: bool = Query(True),
    db: Session = Depends(get_db),
):
    """List all dental services."""
    query = db.query(DentalService)
    if available_only:
        query = query.filter(DentalService.is_available == True)
    return query.order_by(DentalService.name).all()


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: str, db: Session = Depends(get_db)):
    """Get a specific service."""
    from fastapi import HTTPException
    service = db.query(DentalService).filter(DentalService.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    return service
