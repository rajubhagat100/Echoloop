from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.failure import DigitalTwin
from app.schemas.failure import DigitalTwinResponse

router = APIRouter(tags=["Digital Twins"])

@router.get("/digital-twins", response_model=List[DigitalTwinResponse])
def list_digital_twins(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all registered digital twins."""
    twins = db.query(DigitalTwin).offset(skip).limit(limit).all()
    return twins
