from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.failure import Failure
from app.schemas.failure import FailureResponse

router = APIRouter(tags=["Failures"])


@router.get("/failures", response_model=List[FailureResponse])
def get_failures(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all detected failure records with their associated root causes and digital twins."""
    failures = (
        db.query(Failure)
        .options(
            joinedload(Failure.root_causes),
            joinedload(Failure.digital_twins),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )
    return failures


@router.get("/failures/{id}", response_model=FailureResponse)
def get_failure(id: UUID, db: Session = Depends(get_db)):
    """Retrieve details for a specific failure by its UUID."""
    failure = (
        db.query(Failure)
        .options(
            joinedload(Failure.root_causes),
            joinedload(Failure.digital_twins),
        )
        .filter(Failure.id == id)
        .first()
    )
    if not failure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failure with id '{id}' not found",
        )
    return failure
