from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.test import Evaluation
from app.schemas.evaluation import EvaluationResponse

router = APIRouter(tags=["Evaluations"])


@router.get("/evaluations/{id}", response_model=EvaluationResponse)
def get_evaluation(id: UUID, db: Session = Depends(get_db)):
    """Retrieve an evaluation report by its UUID."""
    evaluation = db.query(Evaluation).filter(Evaluation.id == id).first()
    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation with id '{id}' not found",
        )
    return evaluation
