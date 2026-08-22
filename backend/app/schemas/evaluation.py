from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class EvaluationCreate(BaseModel):
    test_run_id: Optional[UUID] = None
    score: Optional[float] = None
    confidence_score: Optional[float] = None
    failure_detected: bool = False
    human_review_required: bool = False
    reason: Optional[str] = None
    status: str = "completed"


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    test_run_id: Optional[UUID] = None
    score: Optional[float] = None
    confidence_score: Optional[float] = None
    failure_detected: bool = False
    human_review_required: bool = False
    reason: Optional[str] = None
    status: str = "completed"
    created_at: datetime
