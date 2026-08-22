"""Deterministic Scoring Engine (Module 3).

Public surface: the stateless ``ScoringEngine``, the ``ScoringConfig`` and
the validation helpers/errors.
"""

from __future__ import annotations

from .config import ScoringConfig
from .engine import ScoringEngine
from .errors import (
    InvalidScoresError,
    InvalidThresholdsError,
    InvalidWeightsError,
    ScoringError,
)
from .validators import (
    WEIGHT_TOLERANCE,
    validate_scores,
    validate_thresholds,
    validate_weights,
)

__all__ = [
    "InvalidScoresError",
    "InvalidThresholdsError",
    "InvalidWeightsError",
    "ScoringConfig",
    "ScoringEngine",
    "ScoringError",
    "WEIGHT_TOLERANCE",
    "validate_scores",
    "validate_thresholds",
    "validate_weights",
]
