"""Contract for the deterministic scoring engine output."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator

from .common import EvaluationStatus, PerformanceCategory, Severity
from .dimensions import DEFAULT_PASS_THRESHOLD


class DimensionContribution(BaseModel):
    """Per-dimension breakdown of the weighted overall score."""

    raw_score: float = Field(ge=0.0, le=100.0, description="Judge score before weighting.")
    weight: float = Field(ge=0.0, le=1.0, description="Effective weight applied.")
    contribution: float = Field(ge=0.0, description="raw_score * weight (unrounded).")


class ScoreResult(BaseModel):
    """Deterministic scoring output for a single evaluation.

    Produced by the Scoring Engine from a JudgeResult and a ScoringConfig.
    ``overall_score`` is the weighted average on a 0-100 scale, rounded to
    ``rounding_precision`` decimal places.

    When a dimension is not applicable (e.g. recovery on a scenario that did
    not require recovery), that dimension is excluded from ``dimension_scores``
    and the effective ``weights`` are renormalized to sum to 1.0 over the
    dimensions that were scored.
    """

    dimension_scores: dict[str, float] = Field(
        description="Per-dimension scores on a 0-100 scale (excludes not-applicable dimensions)."
    )
    weighted_contributions: dict[str, float] = Field(
        description="Flat map of raw_score * weight per dimension (unrounded)."
    )
    dimension_contributions: dict[str, DimensionContribution] = Field(
        description="Structured per-dimension breakdown (raw score, weight, contribution)."
    )
    overall_score: float = Field(ge=0.0, le=100.0, description="Weighted overall score (0-100).")
    status: EvaluationStatus = Field(description="Pass/fail derived from the pass threshold.")
    performance_category: PerformanceCategory = Field(
        description="Performance band derived from the overall score."
    )
    severity: Severity = Field(description="Score-based severity derived from the overall score.")
    weights: dict[str, float] = Field(description="Effective weights used for this computation.")
    pass_threshold: float = Field(
        default=DEFAULT_PASS_THRESHOLD, ge=0.0, le=100.0, description="Threshold used for pass/fail."
    )
    rounding_precision: int = Field(
        default=2, ge=0, le=6, description="Decimal places used on the final overall score."
    )

    @model_validator(mode="after")
    def _validate_consistency(self) -> "ScoreResult":
        dims = set(self.dimension_scores)
        weights = set(self.weights)
        if dims != weights:
            missing = sorted(weights - dims)
            extra = sorted(dims - weights)
            raise ValueError(
                f"ScoreResult dimension_scores must match weights (missing={missing}, extra={extra})"
            )
        if not dims:
            raise ValueError("ScoreResult must contain at least one scored dimension")
        if set(self.weighted_contributions) != dims:
            raise ValueError("ScoreResult weighted_contributions must cover the same dimensions")
        if set(self.dimension_contributions) != dims:
            raise ValueError("ScoreResult dimension_contributions must cover the same dimensions")
        for name in dims:
            if self.dimension_contributions[name].raw_score != self.dimension_scores[name]:
                raise ValueError(f"ScoreResult breakdown raw_score for {name!r} mismatch")
        return self

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump()
