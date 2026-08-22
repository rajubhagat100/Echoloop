"""Failure Detection Engine (Module 5).

Public surface: the deterministic ``FailureDetector``, ``FailureDetectionConfig``
and the individual detection rules.
"""

from __future__ import annotations

from .config import (
    DEFAULT_DIMENSION_THRESHOLDS,
    DEFAULT_RULE_PRIORITY,
    DETECTABLE_FAILURES,
    FailureDetectionConfig,
)
from .detector import FailureDetector
from .evidence import (
    combined_judge_text,
    distance_confidence,
    has_any,
    keyword_confidence,
    make_evidence,
)
from .rules import DETECTION_RULES, RuleHit
from .severity import calculate_failure_severity

__all__ = [
    "DEFAULT_DIMENSION_THRESHOLDS",
    "DEFAULT_RULE_PRIORITY",
    "DETECTABLE_FAILURES",
    "DETECTION_RULES",
    "FailureDetectionConfig",
    "FailureDetector",
    "RuleHit",
    "calculate_failure_severity",
    "combined_judge_text",
    "distance_confidence",
    "has_any",
    "keyword_confidence",
    "make_evidence",
]
