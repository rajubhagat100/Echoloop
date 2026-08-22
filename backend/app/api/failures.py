from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.failure import Failure
from app.schemas.failure import FailureResponse, FailureStatusUpdate, ReplayResponse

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

@router.patch("/failures/{id}/status", response_model=FailureResponse)
def update_failure_status(id: UUID, payload: FailureStatusUpdate, db: Session = Depends(get_db)):
    """Update human review status."""
    failure = db.query(Failure).filter(Failure.id == id).first()
    if not failure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failure with id '{id}' not found",
        )
    failure.status = payload.status
    db.commit()
    db.refresh(failure)
    return failure

@router.post("/failures/{id}/replay", response_model=ReplayResponse)
def replay_failure(id: UUID, db: Session = Depends(get_db)):
    """Enqueue a job to replay a failure."""
    failure = db.query(Failure).filter(Failure.id == id).first()
    if not failure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failure with id '{id}' not found",
        )
    
    # Enqueue a mock task id for replay since the worker handles 'analysis' and 'test_run'
    # Actually, we can reuse enqueue_job from analysis
    from app.workers.queue import enqueue_job, TEST_RUN_QUEUE, QueueUnavailableError
    
    try:
        task_id = enqueue_job(TEST_RUN_QUEUE, {"failure_id": str(id), "action": "replay"}, raise_on_error=True)
    except QueueUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background queue service is currently unavailable.",
        ) from e

    return ReplayResponse(
        status="enqueued",
        task_id=task_id,
        message="Replay job enqueued successfully"
    )
