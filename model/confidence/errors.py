"""Explicit error types for the confidence layer."""

from __future__ import annotations


class ConfidenceError(Exception):
    """Base class for all confidence engine errors."""


class InvalidConfidenceFactorError(ConfidenceError):
    """A confidence factor is not a finite number in [0, 1]."""


class InvalidConfidenceWeightsError(ConfidenceError):
    """Factor weights violate the coverage/range/sum constraints."""
