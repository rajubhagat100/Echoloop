"""Configurable parameters for the failure detection engine."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from model.schemas import FailureType, Severity
from model.schemas.dimensions import DEFAULT_CONFIDENCE_THRESHOLD, DIMENSIONS

#: Failure types the rules can produce (all except NONE).
DETECTABLE_FAILURES: tuple[FailureType, ...] = (
    FailureType.POLICY_VIOLATION,
    FailureType.WRONG_ACTION,
    FailureType.HALLUCINATION,
    FailureType.CONTEXT_LOSS,
    FailureType.RECOVERY_FAILURE,
    FailureType.INCOMPLETE_RESPONSE,
    FailureType.INCONSISTENT_RESPONSE,
    FailureType.INCORRECT_ANSWER,
    FailureType.JUDGE_DISAGREEMENT,
    FailureType.LOW_CONFIDENCE,
    FailureType.UNKNOWN_FAILURE,
)

#: Default classification priority (first = highest). Evidence-driven rules
#: still run independently; this only decides the primary failure.
DEFAULT_RULE_PRIORITY: list[FailureType] = list(DETECTABLE_FAILURES)

DEFAULT_DIMENSION_THRESHOLDS: dict[str, float] = {
    "correctness": 50.0,
    "context_handling": 40.0,
    "recovery": 40.0,
    "policy_compliance": 60.0,
    "conversation_quality": 40.0,
}


def _default_severity() -> dict[FailureType, Severity]:
    return {
        FailureType.POLICY_VIOLATION: Severity.HIGH,
        FailureType.WRONG_ACTION: Severity.HIGH,
        FailureType.HALLUCINATION: Severity.HIGH,
        FailureType.CONTEXT_LOSS: Severity.MEDIUM,
        FailureType.RECOVERY_FAILURE: Severity.MEDIUM,
        FailureType.INCOMPLETE_RESPONSE: Severity.MEDIUM,
        FailureType.INCONSISTENT_RESPONSE: Severity.MEDIUM,
        FailureType.INCORRECT_ANSWER: Severity.MEDIUM,
        FailureType.JUDGE_DISAGREEMENT: Severity.MEDIUM,
        FailureType.LOW_CONFIDENCE: Severity.LOW,
        FailureType.UNKNOWN_FAILURE: Severity.HIGH,
    }


def _default_actions() -> dict[FailureType, str]:
    return {
        FailureType.INCORRECT_ANSWER: "Re-run scenario with corrected expected behavior.",
        FailureType.CONTEXT_LOSS: "Replay scenario with preserved conversation context.",
        FailureType.HALLUCINATION: "Verify response against source evidence.",
        FailureType.RECOVERY_FAILURE: "Replay recovery scenario.",
        FailureType.POLICY_VIOLATION: "Escalate for policy review.",
        FailureType.WRONG_ACTION: "Replay action with explicit constraints.",
        FailureType.INCOMPLETE_RESPONSE: "Retry with required response structure.",
        FailureType.INCONSISTENT_RESPONSE: "Replay conversation and verify state consistency.",
        FailureType.LOW_CONFIDENCE: "Request additional evaluation evidence.",
        FailureType.JUDGE_DISAGREEMENT: "Send to evaluator review.",
        FailureType.UNKNOWN_FAILURE: "Require manual investigation.",
    }


class FailureDetectionConfig(BaseModel):
    """All knobs the failure detector reads.

    Validated strictly at construction: the rule priority, severity map and
    recommended-action map must cover every detectable failure exactly once.
    """

    model_config = ConfigDict(validate_assignment=True)

    rule_priority: list[FailureType] = Field(
        default_factory=lambda: list(DEFAULT_RULE_PRIORITY),
        description="Order used to select the primary failure (first = highest priority).",
    )
    dimension_thresholds: dict[str, float] = Field(
        default_factory=lambda: dict(DEFAULT_DIMENSION_THRESHOLDS),
        description="Score below which a dimension is considered failing.",
    )
    low_confidence_threshold: float = Field(
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Evaluation confidence below this triggers the LOW_CONFIDENCE rule.",
    )
    classify_low_confidence_as_failure: bool = Field(
        default=True,
        description="Whether LOW_CONFIDENCE sets failure_detected=True (otherwise it is just a flag).",
    )
    low_score_threshold: float = Field(
        default=50.0,
        ge=0.0,
        le=100.0,
        description="Overall score below this (with no specific match) triggers UNKNOWN_FAILURE.",
    )
    severity_escalation_score: float = Field(
        default=30.0,
        ge=0.0,
        le=100.0,
        description="Source dimension score below this escalates failure severity by one level.",
    )
    failure_severity: dict[FailureType, Severity] = Field(
        default_factory=_default_severity,
        description="Base severity per failure type.",
    )
    recommended_actions: dict[FailureType, str] = Field(
        default_factory=_default_actions,
        description="Recommended action per failure type.",
    )
    judge_disagreement_correctness_floor: float = Field(
        default=70.0,
        ge=0.0,
        le=100.0,
        description="Correctness must be at or above this for the JUDGE_DISAGREEMENT rule to fire.",
    )

    @model_validator(mode="after")
    def _validate(self) -> "FailureDetectionConfig":
        detectables = set(DETECTABLE_FAILURES)

        priority = list(self.rule_priority)
        if set(priority) != detectables:
            raise ValueError(
                f"rule_priority must cover every detectable failure exactly once; "
                f"got {sorted(t.value for t in priority)}"
            )
        if len(priority) != len(set(priority)):
            raise ValueError("rule_priority must not contain duplicates")

        if set(self.failure_severity) != detectables:
            raise ValueError("failure_severity must cover every detectable failure type")

        if set(self.recommended_actions) != detectables:
            raise ValueError("recommended_actions must cover every detectable failure type")

        thresholds = set(self.dimension_thresholds)
        if thresholds != set(DIMENSIONS):
            raise ValueError(
                f"dimension_thresholds must cover exactly {sorted(DIMENSIONS)}; got {sorted(thresholds)}"
            )
        for name, value in self.dimension_thresholds.items():
            if not (0.0 <= value <= 100.0):
                raise ValueError(f"dimension_thresholds[{name!r}] must be within [0, 100]")

        return self
