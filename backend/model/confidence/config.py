"""Configurable parameters for the confidence engine."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from model.schemas.common import ConfidenceLevel
from model.schemas.dimensions import DEFAULT_CONFIDENCE_THRESHOLD
from model.scoring.validators import validate_thresholds

from .validators import default_factor_weights, validate_confidence_weights


def _default_level_thresholds() -> dict[ConfidenceLevel, float]:
    return {
        ConfidenceLevel.VERY_HIGH: 0.90,
        ConfidenceLevel.HIGH: 0.75,
        ConfidenceLevel.MEDIUM: 0.60,
        ConfidenceLevel.LOW: 0.40,
        ConfidenceLevel.VERY_LOW: 0.0,
    }


class ConfidenceConfig(BaseModel):
    """All knobs the confidence engine reads.

    Validation is strict: invalid weights or level thresholds raise an
    explicit error at construction time.
    """

    model_config = ConfigDict(validate_assignment=True)

    weights: dict[str, float] = Field(
        default_factory=default_factor_weights,
        description="Factor weights that must sum to 1.0.",
    )
    confidence_threshold: float = Field(
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Confidence >= threshold is trusted, below needs human review.",
    )
    level_thresholds: dict[ConfidenceLevel, float] = Field(
        default_factory=_default_level_thresholds,
        description="Lower-bound thresholds mapping confidence to a level.",
    )
    rounding_precision: int = Field(
        default=2,
        ge=0,
        le=6,
        description="Decimal places on the final confidence value.",
    )

    @model_validator(mode="after")
    def _validate(self) -> "ConfidenceConfig":
        validate_confidence_weights(self.weights)
        validate_thresholds(
            self.level_thresholds,
            expected=frozenset(ConfidenceLevel),
            label="confidence level",
        )
        return self
