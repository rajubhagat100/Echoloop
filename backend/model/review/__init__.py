"""Handle-Being-Wrong Engine (Module 6).

Public surface: the deterministic ``ReviewDecisionEngine``, ``HandleBeingWrongConfig``,
trigger detection, priority resolution and the re-evaluation contract builders.
"""

from __future__ import annotations

from .config import (
    ALL_TRIGGERS,
    DEFAULT_TRIGGER_PRIORITY,
    HandleBeingWrongConfig,
)
from .engine import ReviewDecisionEngine
from .priority import resolve_review_priority
from .re_evaluation import (
    ADDITIONAL_EVIDENCE,
    INDEPENDENT_SECOND_PASS,
    build_re_evaluation_request,
)
from .triggers import (
    detect_all_triggers,
    detect_ambiguous_expectation,
    detect_expected_actual_conflict,
    detect_failure_classification_uncertain,
    detect_high_impact_failure,
    detect_judge_evidence_conflict,
    detect_judge_score_anomaly,
    detect_low_evaluation_confidence,
    detect_missing_critical_context,
    detect_multiple_failures,
    detect_score_evidence_conflict,
)

__all__ = [
    "ADDITIONAL_EVIDENCE",
    "ALL_TRIGGERS",
    "DEFAULT_TRIGGER_PRIORITY",
    "HandleBeingWrongConfig",
    "INDEPENDENT_SECOND_PASS",
    "ReviewDecisionEngine",
    "build_re_evaluation_request",
    "detect_all_triggers",
    "detect_ambiguous_expectation",
    "detect_expected_actual_conflict",
    "detect_failure_classification_uncertain",
    "detect_high_impact_failure",
    "detect_judge_evidence_conflict",
    "detect_judge_score_anomaly",
    "detect_low_evaluation_confidence",
    "detect_missing_critical_context",
    "detect_multiple_failures",
    "detect_score_evidence_conflict",
    "resolve_review_priority",
]
