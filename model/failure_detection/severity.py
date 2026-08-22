"""Deterministic failure-severity calculation.

Failure severity is a separate concept from ScoreResult.severity (which is
score-based). Base severity comes from the configured per-type map, then may
escalate one level when the source dimension score is very low.
"""

from __future__ import annotations

from model.schemas import FailureType, Severity

_ORDER = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]


def _escalate(severity: Severity) -> Severity:
    if severity in _ORDER:
        index = _ORDER.index(severity)
        if index < len(_ORDER) - 1:
            return _ORDER[index + 1]
    return severity


def calculate_failure_severity(
    failure_type: FailureType,
    source_score: float | None,
    base_severity: Severity,
    *,
    escalation_score: float,
) -> Severity:
    """Return the severity for a detected failure.

    Args:
        failure_type: the detected primary failure (kept for future rule types).
        source_score: score of the source dimension, if any.
        base_severity: configured base severity for the failure type.
        escalation_score: source scores below this escalate by one level.
    """
    severity = base_severity if base_severity != Severity.NONE else Severity.LOW
    if source_score is not None and source_score < escalation_score:
        severity = _escalate(severity)
    return severity
