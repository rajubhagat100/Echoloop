"""Validation for dimension scores, weights and classification thresholds.

Everything here is pure and deterministic. Invalid input raises an explicit
error; nothing is silently clamped, renormalized or defaulted.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from model.schemas.dimensions import DIMENSIONS

from .errors import InvalidScoresError, InvalidThresholdsError, InvalidWeightsError

#: Allowed deviation of the weight sum from 1.0 (floating-point tolerance).
WEIGHT_TOLERANCE = 1e-4


def _reject_non_number(
    value: object,
    name: str,
    *,
    label: str,
    error_type: type[InvalidWeightsError] | type[InvalidScoresError] | type[InvalidThresholdsError],
) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise error_type(f"{label} {name!r} must be a number, got {type(value).__name__}")
    if math.isnan(value) or math.isinf(value):  # type: ignore[arg-type]
        raise error_type(f"{label} {name!r} must be finite, got {value!r}")


def validate_weights(weights: Mapping[str, float]) -> dict[str, float]:
    """Validate that ``weights`` covers exactly the dimensions and sums to 1.0."""

    weights = dict(weights)
    missing = sorted(set(DIMENSIONS) - set(weights))
    extra = sorted(set(weights) - set(DIMENSIONS))
    issues = []
    if missing:
        issues.append(f"missing weights for {missing}")
    if extra:
        issues.append(f"unexpected weight keys {extra}")
    if issues:
        raise InvalidWeightsError("; ".join(issues))

    for dim, weight in weights.items():
        _reject_non_number(weight, dim, label="weight", error_type=InvalidWeightsError)
        if weight < 0:
            raise InvalidWeightsError(f"weight for {dim!r} must be >= 0, got {weight}")
        if weight > 1:
            raise InvalidWeightsError(f"weight for {dim!r} must be <= 1, got {weight}")

    total = sum(weights.values())
    if abs(total - 1.0) > WEIGHT_TOLERANCE:
        raise InvalidWeightsError(
            f"weights must sum to 1.0 (tolerance {WEIGHT_TOLERANCE}), got {total:.6f}"
        )
    return weights


def validate_scores(scores: Mapping[str, float]) -> dict[str, float]:
    """Validate individual dimension scores.

    Checks that every key is a known dimension, no value is ``None``, and
    every value is a finite number within [0, 100]. Full dimension coverage
    is the caller's responsibility (the engine checks it before filtering
    not-applicable dimensions).
    """

    scores = dict(scores)
    extra = sorted(set(scores) - set(DIMENSIONS))
    if extra:
        raise InvalidScoresError(f"unexpected score keys {extra}")

    for dim, score in scores.items():
        if score is None:
            raise InvalidScoresError(
                f"score for {dim!r} is None; None is only allowed for 'recovery' when "
                "recovery is not applicable"
            )
        _reject_non_number(score, dim, label="score", error_type=InvalidScoresError)
        if score < 0 or score > 100:
            raise InvalidScoresError(f"score for {dim!r} must be within [0, 100], got {score}")

    return scores


def validate_thresholds(
    thresholds: Mapping[object, float],
    *,
    expected: frozenset[object],
    label: str,
) -> dict[str, float]:
    """Validate classification thresholds.

    Requirements:
    - every expected key is present (no gaps, no surprises);
    - values are numbers, strictly descending, and the lowest is <= 0 so that
      every possible score maps to a label.
    """

    expected_names = {str(k) for k in expected}
    raw = {str(k): float(v) for k, v in thresholds.items()}
    missing = sorted(expected_names - set(raw))
    extra = sorted(set(raw) - expected_names)
    issues = []
    if missing:
        issues.append(f"missing {label} thresholds for {missing}")
    if extra:
        issues.append(f"unexpected {label} thresholds {extra}")
    if issues:
        raise InvalidThresholdsError("; ".join(issues))

    for name, value in raw.items():
        _reject_non_number(value, name, label=f"{label} threshold", error_type=InvalidThresholdsError)

    values = list(raw.values())
    for higher, lower in zip(values, values[1:]):
        if lower >= higher:
            raise InvalidThresholdsError(
                f"{label} thresholds must be strictly descending, got {values}"
            )
    if min(values) > 0:
        raise InvalidThresholdsError(
            f"lowest {label} threshold must be <= 0 so every score maps to a label"
        )

    return raw
