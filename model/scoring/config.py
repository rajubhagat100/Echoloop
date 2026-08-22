"""Configurable parameters for the deterministic scoring engine."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from model.schemas.common import PerformanceCategory, Severity
from model.schemas.dimensions import DEFAULT_PASS_THRESHOLD, DEFAULT_WEIGHTS

from .validators import validate_thresholds, validate_weights


def _default_category_thresholds() -> dict[PerformanceCategory, float]:
    return {
        PerformanceCategory.EXCELLENT: 90.0,
        PerformanceCategory.GOOD: 80.0,
        PerformanceCategory.ACCEPTABLE: 70.0,
        PerformanceCategory.POOR: 50.0,
        PerformanceCategory.CRITICAL: 0.0,
    }


def _default_severity_thresholds() -> dict[Severity, float]:
    return {
        Severity.NONE: 90.0,
        Severity.LOW: 80.0,
        Severity.MEDIUM: 70.0,
        Severity.HIGH: 50.0,
        Severity.CRITICAL: 0.0,
    }


class ScoringConfig(BaseModel):
    """All knobs the scoring engine reads.

    Validation is strict: invalid weights or thresholds raise an explicit
    error at construction time instead of being silently fixed.
    """

    model_config = ConfigDict(validate_assignment=True)

    weights: dict[str, float] = Field(
        default_factory=lambda: dict(DEFAULT_WEIGHTS),
        description="Per-dimension weights that must sum to 1.0.",
    )
    pass_threshold: float = Field(
        default=DEFAULT_PASS_THRESHOLD,
        ge=0.0,
        le=100.0,
        description="Overall score >= threshold -> PASS, otherwise FAIL.",
    )
    rounding_precision: int = Field(
        default=2,
        ge=0,
        le=6,
        description="Decimal places on the user-facing overall score.",
    )
    category_thresholds: dict[PerformanceCategory, float] = Field(
        default_factory=_default_category_thresholds,
        description="Lower-bound thresholds mapping overall score to a performance category.",
    )
    severity_thresholds: dict[Severity, float] = Field(
        default_factory=_default_severity_thresholds,
        description="Lower-bound thresholds mapping overall score to a score-based severity.",
    )

    @model_validator(mode="after")
    def _validate(self) -> "ScoringConfig":
        validate_weights(self.weights)
        validate_thresholds(
            self.category_thresholds,
            expected=frozenset(PerformanceCategory),
            label="category",
        )
        validate_thresholds(
            self.severity_thresholds,
            expected=frozenset(Severity),
            label="severity",
        )
        return self
