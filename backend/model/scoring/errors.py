"""Explicit error types for the deterministic scoring layer.

Scoring is pure arithmetic and must fail loudly on invalid input rather than
silently normalizing or fabricating a result.
"""

from __future__ import annotations


class ScoringError(Exception):
    """Base class for all scoring errors."""


class InvalidWeightsError(ScoringError):
    """Weights violate the dimension/range/sum constraints."""


class InvalidScoresError(ScoringError):
    """Dimension scores violate the [0, 100] range or dimension constraints."""


class InvalidThresholdsError(ScoringError):
    """Category/severity thresholds are incomplete, unordered or out of range."""
