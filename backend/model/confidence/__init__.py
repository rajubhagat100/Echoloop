"""Confidence Engine (Module 4).

Public surface: the stateless ``ConfidenceEngine``, ``ConfidenceConfig``,
the deterministic factor calculators and validation/error types.
"""

from __future__ import annotations

from .config import ConfidenceConfig
from .consistency import calculate_score_consistency
from .context import calculate_context_completeness
from .engine import ConfidenceEngine
from .errors import (
    ConfidenceError,
    InvalidConfidenceFactorError,
    InvalidConfidenceWeightsError,
)
from .evidence import calculate_evidence_quality
from .validators import (
    CONFIDENCE_FACTORS,
    validate_confidence_weights,
    validate_factor,
)

__all__ = [
    "CONFIDENCE_FACTORS",
    "ConfidenceConfig",
    "ConfidenceEngine",
    "ConfidenceError",
    "InvalidConfidenceFactorError",
    "InvalidConfidenceWeightsError",
    "calculate_context_completeness",
    "calculate_evidence_quality",
    "calculate_score_consistency",
    "validate_confidence_weights",
    "validate_factor",
]
