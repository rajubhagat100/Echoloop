"""Structured service error helpers."""

from __future__ import annotations

from model.schemas import EvaluationError


def build_error(stage: str, exc: Exception, *, recoverable: bool = False) -> EvaluationError:
    """Convert an exception into the public EvaluationError schema."""

    return EvaluationError(
        stage=stage,
        error_type=type(exc).__name__,
        message=str(exc) or type(exc).__name__,
        recoverable=recoverable,
        details={},
    )


__all__ = ["EvaluationError", "build_error"]
