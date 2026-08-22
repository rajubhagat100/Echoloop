"""Configurable parameters for the handle-being-wrong engine."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from model.schemas import (
    FailureType,
    ReviewDecisionType,
    ReviewPriority,
    ReviewTrigger,
    Severity,
)
from model.schemas.dimensions import DEFAULT_CONFIDENCE_THRESHOLD

ALL_TRIGGERS: tuple[ReviewTrigger, ...] = (
    ReviewTrigger.HIGH_IMPACT_FAILURE,
    ReviewTrigger.MISSING_CRITICAL_CONTEXT,
    ReviewTrigger.JUDGE_EVIDENCE_CONFLICT,
    ReviewTrigger.EXPECTED_ACTUAL_CONFLICT,
    ReviewTrigger.SCORE_EVIDENCE_CONFLICT,
    ReviewTrigger.AMBIGUOUS_EXPECTATION,
    ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN,
    ReviewTrigger.MULTIPLE_FAILURES,
    ReviewTrigger.LOW_EVALUATION_CONFIDENCE,
    ReviewTrigger.JUDGE_SCORE_ANOMALY,
)

#: First = highest priority. When multiple triggers fire, the primary is the
#: highest-priority one; the rest are kept as secondary.
DEFAULT_TRIGGER_PRIORITY: list[ReviewTrigger] = list(ALL_TRIGGERS)


def _default_trigger_decisions() -> dict[ReviewTrigger, ReviewDecisionType]:
    return {
        ReviewTrigger.HIGH_IMPACT_FAILURE: ReviewDecisionType.ESCALATE,
        ReviewTrigger.MISSING_CRITICAL_CONTEXT: ReviewDecisionType.INSUFFICIENT_EVIDENCE,
        ReviewTrigger.JUDGE_EVIDENCE_CONFLICT: ReviewDecisionType.RE_EVALUATE,
        ReviewTrigger.EXPECTED_ACTUAL_CONFLICT: ReviewDecisionType.RE_EVALUATE,
        ReviewTrigger.SCORE_EVIDENCE_CONFLICT: ReviewDecisionType.RE_EVALUATE,
        ReviewTrigger.AMBIGUOUS_EXPECTATION: ReviewDecisionType.INSUFFICIENT_EVIDENCE,
        ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN: ReviewDecisionType.RE_EVALUATE,
        ReviewTrigger.MULTIPLE_FAILURES: ReviewDecisionType.HUMAN_REVIEW,
        ReviewTrigger.LOW_EVALUATION_CONFIDENCE: ReviewDecisionType.HUMAN_REVIEW,
        ReviewTrigger.JUDGE_SCORE_ANOMALY: ReviewDecisionType.HUMAN_REVIEW,
    }


def _default_trigger_priorities() -> dict[ReviewTrigger, ReviewPriority]:
    return {
        ReviewTrigger.HIGH_IMPACT_FAILURE: ReviewPriority.CRITICAL,
        ReviewTrigger.MISSING_CRITICAL_CONTEXT: ReviewPriority.HIGH,
        ReviewTrigger.JUDGE_EVIDENCE_CONFLICT: ReviewPriority.HIGH,
        ReviewTrigger.EXPECTED_ACTUAL_CONFLICT: ReviewPriority.HIGH,
        ReviewTrigger.SCORE_EVIDENCE_CONFLICT: ReviewPriority.HIGH,
        ReviewTrigger.AMBIGUOUS_EXPECTATION: ReviewPriority.MEDIUM,
        ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN: ReviewPriority.MEDIUM,
        ReviewTrigger.MULTIPLE_FAILURES: ReviewPriority.HIGH,
        ReviewTrigger.LOW_EVALUATION_CONFIDENCE: ReviewPriority.MEDIUM,
        ReviewTrigger.JUDGE_SCORE_ANOMALY: ReviewPriority.LOW,
    }


def _default_trigger_reasons() -> dict[ReviewTrigger, str]:
    return {
        ReviewTrigger.LOW_EVALUATION_CONFIDENCE: "Evaluation confidence is below threshold.",
        ReviewTrigger.JUDGE_EVIDENCE_CONFLICT: "Judge score conflicts with the available evidence.",
        ReviewTrigger.EXPECTED_ACTUAL_CONFLICT: "Expected behavior and actual response disagree but the judge did not reflect it.",
        ReviewTrigger.MISSING_CRITICAL_CONTEXT: "Critical evaluation context is missing or incomplete.",
        ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN: "Failure classification is uncertain.",
        ReviewTrigger.MULTIPLE_FAILURES: "Multiple failures were detected.",
        ReviewTrigger.SCORE_EVIDENCE_CONFLICT: "Overall score conflicts with detected failure evidence.",
        ReviewTrigger.JUDGE_SCORE_ANOMALY: "Judge dimension scores are highly inconsistent.",
        ReviewTrigger.AMBIGUOUS_EXPECTATION: "Expected behavior is ambiguous or insufficiently precise.",
        ReviewTrigger.HIGH_IMPACT_FAILURE: "A high-impact failure requires escalation.",
    }


class HandleBeingWrongConfig(BaseModel):
    """All knobs the handle-being-wrong engine reads.

    Trigger priority, decision mapping, review priorities and reason text are
    all configurable. Validated strictly at construction.
    """

    model_config = ConfigDict(validate_assignment=True)

    confidence_threshold: float = Field(
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Evaluation confidence below this triggers LOW_EVALUATION_CONFIDENCE.",
    )
    failure_confidence_threshold: float = Field(
        default=0.55,
        ge=0.0,
        le=1.0,
        description="Failure classification confidence below this is uncertain.",
    )
    conflict_correctness_floor: float = Field(
        default=70.0,
        ge=0.0,
        le=100.0,
        description="Correctness at/above this is required for score-vs-evidence conflict triggers.",
    )
    high_score_threshold: float = Field(
        default=70.0,
        ge=0.0,
        le=100.0,
        description="Overall score at/above this counts as 'high' for SCORE_EVIDENCE_CONFLICT.",
    )
    missing_context_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Context-completeness factor below this triggers MISSING_CRITICAL_CONTEXT.",
    )
    score_anomaly_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Score-consistency below this triggers JUDGE_SCORE_ANOMALY.",
    )
    high_impact_severity: Severity = Field(
        default=Severity.CRITICAL,
        description="Failure severity at/above this triggers HIGH_IMPACT_FAILURE.",
    )
    high_impact_types: set[FailureType] = Field(
        default_factory=lambda: {FailureType.POLICY_VIOLATION, FailureType.WRONG_ACTION, FailureType.HALLUCINATION},
        description="Failure types that always trigger HIGH_IMPACT_FAILURE.",
    )
    min_multiple_failures: int = Field(
        default=2,
        ge=2,
        description="Total distinct failures at/above this triggers MULTIPLE_FAILURES.",
    )
    ambiguous_expectation_min_length: int = Field(
        default=12,
        ge=1,
        description="Expected behavior shorter than this is considered ambiguous.",
    )
    ambiguous_words: list[str] = Field(
        default_factory=lambda: ["good", "nice", "best", "appropriate", "proper", "properly", "adequate", "reasonable", "satisfactorily"],
        description="Words that make an expected behavior ambiguous.",
    )
    low_confidence_priority_escalation: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Low-confidence priority escalates MEDIUM->HIGH below this confidence.",
    )
    trigger_priority: list[ReviewTrigger] = Field(
        default_factory=lambda: list(DEFAULT_TRIGGER_PRIORITY),
        description="Order used to select the primary trigger (first = highest priority).",
    )
    trigger_decisions: dict[ReviewTrigger, ReviewDecisionType] = Field(
        default_factory=_default_trigger_decisions,
        description="Primary trigger -> decision mapping.",
    )
    trigger_review_priorities: dict[ReviewTrigger, ReviewPriority] = Field(
        default_factory=_default_trigger_priorities,
        description="Per-trigger base review priority.",
    )
    trigger_reasons: dict[ReviewTrigger, str] = Field(
        default_factory=_default_trigger_reasons,
        description="Human-readable reason per trigger.",
    )

    @model_validator(mode="after")
    def _validate(self) -> "HandleBeingWrongConfig":
        expected = set(ALL_TRIGGERS)
        if set(self.trigger_priority) != expected:
            raise ValueError("trigger_priority must cover every trigger exactly once")
        if len(self.trigger_priority) != len(set(self.trigger_priority)):
            raise ValueError("trigger_priority must not contain duplicates")
        if set(self.trigger_decisions) != expected:
            raise ValueError("trigger_decisions must cover every trigger")
        if set(self.trigger_review_priorities) != expected:
            raise ValueError("trigger_review_priorities must cover every trigger")
        if set(self.trigger_reasons) != expected:
            raise ValueError("trigger_reasons must cover every trigger")
        return self
