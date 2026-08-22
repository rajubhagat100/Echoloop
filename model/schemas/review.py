"""Contracts for the handle-being-wrong engine and human review.

The handle-being-wrong engine decides whether an evaluation can be trusted or
must be escalated (Module 6). The contracts here are structured data only -
no database tables, queues or UI.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field, model_validator

from .common import (
    FailureType,
    ReviewDecisionType,
    ReviewPriority,
    ReviewStatus,
    ReviewTrigger,
    Severity,
)
from .failure import FailureEvidence


class HumanReviewCase(BaseModel):
    """A single case queued for human review.

    Produced whenever the evaluation is too uncertain to trust on its own:
    low evaluator confidence, judge/evaluator disagreement, or a detected
    discrepancy between expected and actual behavior.
    """

    case_id: str = Field(min_length=1, description="Unique ID of the review case.")
    evaluation_id: str = Field(min_length=1, description="ID of the originating evaluation.")
    call_id: str = Field(min_length=1, description="ID of the underlying phone call.")
    agent_version: str = Field(min_length=1)
    reason: str = Field(min_length=1, description="Why this case needs human review.")
    confidence: float = Field(ge=0.0, le=1.0, description="Evaluation confidence at review time.")
    threshold: float = Field(ge=0.0, le=1.0, description="Confidence threshold in effect.")
    disagreement: bool = Field(
        default=False, description="True when expected vs actual evaluation disagree."
    )
    expected_score: float | None = Field(default=None, ge=0.0, le=100.0)
    actual_score: float | None = Field(default=None, ge=0.0, le=100.0)
    status: ReviewStatus = Field(default=ReviewStatus.PENDING)
    notes: str | None = Field(default=None, description="Human reviewer notes once reviewed.")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )


class OriginalEvaluation(BaseModel):
    """Snapshot of the original evaluation that was under review."""

    status: str = Field(description="Original evaluation status (e.g. 'pass').")
    score: float = Field(ge=0.0, le=100.0, description="Original overall score (0-100).")


class ReEvaluationRequest(BaseModel):
    """Contract for requesting another evaluation pass (no LLM call yet)."""

    re_evaluation_required: bool = Field(description="Whether a re-evaluation is needed.")
    reason: str = Field(description="Why a re-evaluation is needed.")
    recommended_method: str = Field(
        default="independent_second_pass", description="Suggested re-evaluation method."
    )
    trigger: ReviewTrigger | None = Field(default=None, description="Triggering review reason.")


class HumanReviewRequest(BaseModel):
    """Structured request to a human reviewer.

    This is the contract Ram's workflow / Anurag's backend can consume. It is
    NOT a database row or a queue message.
    """

    review_id: str = Field(min_length=1, description="Unique ID of the review request.")
    evaluation_id: str | None = Field(default=None, description="Originating evaluation ID, if known.")
    call_id: str = Field(min_length=1, description="ID of the underlying phone call.")
    reason: str = Field(min_length=1, description="Why this needs human review.")
    priority: ReviewPriority = Field(description="Review priority.")
    triggers: list[ReviewTrigger] = Field(default_factory=list)
    original_status: str | None = Field(default=None)
    original_score: float | None = Field(default=None, ge=0.0, le=100.0)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    failure_type: FailureType | None = Field(default=None)
    failure_severity: Severity | None = Field(default=None)
    evidence: list[FailureEvidence] = Field(default_factory=list)
    recommended_action: str = Field(
        default="Review expected vs actual behavior.", description="What the reviewer should do."
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )


class ReviewDecision(BaseModel):
    """Output of the handle-being-wrong engine for one evaluation."""

    decision: ReviewDecisionType = Field(description="What to do with this evaluation.")
    reason: str = Field(description="Human-readable reason for the decision.")
    review_required: bool = Field(description="True when the decision is not ACCEPT.")
    review_priority: ReviewPriority = Field(description="Priority of the review, if required.")
    confidence: float = Field(ge=0.0, le=1.0, description="Evaluation confidence at decision time.")
    triggers: list[ReviewTrigger] = Field(
        default_factory=list, description="All triggers that fired (primary first)."
    )
    primary_trigger: ReviewTrigger | None = Field(default=None)
    secondary_triggers: list[ReviewTrigger] = Field(default_factory=list)
    original_result: OriginalEvaluation | None = Field(default=None)
    recommended_next_step: str = Field(default="")
    re_evaluation: ReEvaluationRequest | None = Field(default=None)
    human_review: HumanReviewRequest | None = Field(default=None)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )

    @model_validator(mode="after")
    def _validate_consistency(self) -> "ReviewDecision":
        if self.decision == ReviewDecisionType.ACCEPT and self.review_required:
            raise ValueError("ACCEPT must not set review_required=True")
        if self.decision != ReviewDecisionType.ACCEPT and not self.review_required:
            raise ValueError("non-ACCEPT decisions must set review_required=True")
        if self.primary_trigger is not None and self.primary_trigger not in self.triggers:
            raise ValueError("primary_trigger must be present in triggers")
        return self
