"""Master evaluation result contract.

Aggregates the output of every component in the evaluation pipeline
(judge -> scoring -> confidence -> failure detection -> human review)
into a single structured result.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from .common import EvaluationStatus, FailureType, Severity
from .confidence import ConfidenceResult
from .failure import FailureResult
from .judge import JudgeResult
from .review import ReviewDecision
from .scores import ScoreResult


class EvaluationError(BaseModel):
    """Structured error emitted by EvaluationService orchestration."""

    stage: str = Field(min_length=1)
    error_type: str = Field(min_length=1)
    message: str = Field(min_length=1)
    recoverable: bool = Field(default=False)
    details: dict[str, Any] = Field(default_factory=dict)


class EvaluationResult(BaseModel):
    """Full structured result of evaluating one agent call.

    This is the canonical object returned by ``EvaluationService.evaluate()``
    and persisted by Anurag's backend. It contains everything downstream
    consumers (UI, regression memory, alerting) need.
    """

    evaluation_id: str = Field(min_length=1, description="Unique ID of this evaluation.")
    call_id: str = Field(min_length=1, description="ID of the underlying phone call.")
    agent_version: str = Field(min_length=1, description="Agent version that was evaluated.")
    dimension_scores: dict[str, float] = Field(
        description="Per-dimension scores on a 0-100 scale."
    )
    overall_score: float = Field(ge=0.0, le=100.0, description="Weighted overall score (0-100).")
    status: EvaluationStatus = Field(description="Pass/fail decision for this evaluation.")
    confidence: float = Field(ge=0.0, le=1.0, description="Aggregated evaluation confidence (0-1).")
    failure_detected: bool = Field(default=False, description="Whether a failure was detected.")
    failure_type: FailureType | None = Field(default=None, description="Detected failure category.")
    severity: Severity = Field(default=Severity.LOW, description="Severity of the outcome.")
    human_review_required: bool = Field(
        default=False, description="True when the verdict must be checked by a human."
    )
    human_review_reason: str | None = Field(
        default=None, description="Why human review is required (low confidence, disagreement, ...)."
    )
    reasoning: str = Field(
        default="", description="Free-text reasoning trail from the judge and downstream engines."
    )
    recommendations: list[str] = Field(
        default_factory=list, description="Suggested next actions from the failure detector."
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="Service result timestamp."
    )
    input_metadata: dict[str, Any] = Field(default_factory=dict)
    judge_result: JudgeResult | None = Field(default=None)
    score_result: ScoreResult | None = Field(default=None)
    confidence_result: ConfidenceResult | None = Field(default=None)
    failure_result: FailureResult | None = Field(default=None)
    review_decision: ReviewDecision | None = Field(default=None)
    overall_status: EvaluationStatus | None = Field(default=None)
    started_at: datetime | None = Field(default=None)
    completed_at: datetime | None = Field(default=None)
    execution_time_ms: int = Field(default=0, ge=0)
    service_version: str | None = Field(default=None)
    errors: list[EvaluationError] = Field(default_factory=list)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Free-form metadata (thresholds used, weights, ...)."
    )
