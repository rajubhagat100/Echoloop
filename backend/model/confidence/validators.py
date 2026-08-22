"""Validation for confidence factors and weights.

Threshold validation for confidence levels reuses the pure, already-tested
validator from the scoring layer to avoid duplicating logic.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from model.scoring.validators import validate_thresholds

from .errors import InvalidConfidenceFactorError, InvalidConfidenceWeightsError

#: The four confidence factors consumed by the engine.
CONFIDENCE_FACTORS: tuple[str, ...] = (
    "judge_confidence",
    "evidence_quality",
    "score_consistency",
    "context_completeness",
)

#: Allowed deviation of the factor-weight sum from 1.0.
WEIGHT_TOLERANCE = 1e-4

_DEFAULT_FACTOR_WEIGHTS: dict[str, float] = {
    "judge_confidence": 0.40,
    "evidence_quality": 0.25,
    "score_consistency": 0.15,
    "context_completeness": 0.20,
}


def validate_confidence_weights(weights: Mapping[str, float]) -> dict[str, float]:
    """Validate that factor weights cover the factors and sum to 1.0."""

    weights = dict(weights)
    missing = sorted(set(CONFIDENCE_FACTORS) - set(weights))
    extra = sorted(set(weights) - set(CONFIDENCE_FACTORS))
    issues = []
    if missing:
        issues.append(f"missing factor weights for {missing}")
    if extra:
        issues.append(f"unexpected factor weight keys {extra}")
    if issues:
        raise InvalidConfidenceWeightsError("; ".join(issues))

    for name, weight in weights.items():
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise InvalidConfidenceWeightsError(
                f"factor weight {name!r} must be a number, got {type(weight).__name__}"
            )
        if math.isnan(weight) or math.isinf(weight):
            raise InvalidConfidenceWeightsError(f"factor weight {name!r} must be finite")
        if weight < 0:
            raise InvalidConfidenceWeightsError(f"factor weight {name!r} must be >= 0")
        if weight > 1:
            raise InvalidConfidenceWeightsError(f"factor weight {name!r} must be <= 1")

    total = sum(weights.values())
    if abs(total - 1.0) > WEIGHT_TOLERANCE:
        raise InvalidConfidenceWeightsError(
            f"factor weights must sum to 1.0 (tolerance {WEIGHT_TOLERANCE}), got {total:.6f}"
        )
    return weights


def validate_factor(value: object, name: str) -> float:
    """Validate a single confidence factor in [0, 1]."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidConfidenceFactorError(
            f"confidence factor {name!r} must be a number, got {type(value).__name__}"
        )
    if math.isnan(value) or math.isinf(value):
        raise InvalidConfidenceFactorError(f"confidence factor {name!r} must be finite")
    if value < 0.0 or value > 1.0:
        raise InvalidConfidenceFactorError(f"confidence factor {name!r} must be within [0, 1]")
    return float(value)


def default_factor_weights() -> dict[str, float]:
    return dict(_DEFAULT_FACTOR_WEIGHTS)
