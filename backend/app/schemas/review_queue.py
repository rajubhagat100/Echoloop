from pydantic import BaseModel
from typing import Optional
from uuid import UUID

class ReviewQueueItemResponse(BaseModel):
    evaluationId: Optional[UUID] = None
    failureId: Optional[UUID] = None
    confidence: float
    disagreement: float
    reason: str
    status: str
