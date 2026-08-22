from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import random

from app.database.connection import get_db
from app.models.test import Evaluation
from app.models.failure import Failure
from app.schemas.review_queue import ReviewQueueItemResponse

router = APIRouter(tags=["Review Queue"])

@router.get("/review-queue", response_model=List[ReviewQueueItemResponse])
def get_review_queue(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    # Find evaluations that need review or have low confidence
    evals = db.query(Evaluation).filter(
        (Evaluation.status == "needs_human_review") | (Evaluation.confidence_score < 0.5)
    ).all()

    # Find failures that need review
    failures = db.query(Failure).filter(
        (Failure.status == "needs_human_review") | (Failure.confidence < 0.5)
    ).all()

    items = []
    for ev in evals:
        # Mocking disagreement for the sake of the schema, in a real app this would come from a model
        disagreement = 24.0
        reason = "Low confidence evaluation" if ev.confidence_score and ev.confidence_score < 0.5 else "Model disagreement"
        items.append(ReviewQueueItemResponse(
            evaluationId=ev.id,
            failureId=None,
            confidence=ev.confidence_score or 0.0,
            disagreement=disagreement,
            reason=reason,
            status=ev.status
        ))

    for f in failures:
        reason = "Low confidence failure analysis" if f.confidence and f.confidence < 0.5 else "Manual review flagged"
        items.append(ReviewQueueItemResponse(
            evaluationId=None,
            failureId=f.id,
            confidence=f.confidence or 0.0,
            disagreement=0.0,
            reason=reason,
            status=f.status
        ))

    return items[skip : skip + limit]
