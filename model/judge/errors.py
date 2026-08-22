"""Explicit, testable error types for the judge layer.

A failed or malformed judge result must never be silently converted into a
pass. Each failure mode raises a specific exception so callers can react
appropriately (retry, route to human review, alert, ...).
"""

from __future__ import annotations


class JudgeError(Exception):
    """Base class for all judge errors."""


class JudgeOutputError(JudgeError):
    """The raw model output could not be turned into a JudgeResult."""


class JudgeEmptyResponseError(JudgeOutputError):
    """The model returned an empty/whitespace-only response."""


class JudgeValidationError(JudgeOutputError):
    """The model returned JSON that failed Pydantic validation."""


class JudgeTimeoutError(JudgeError):
    """The provider call exceeded the configured timeout."""


class JudgeProviderError(JudgeError):
    """The provider failed (API error, network, auth, rate limit, ...)."""
