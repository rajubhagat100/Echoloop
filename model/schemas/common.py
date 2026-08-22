"""Shared enums used across the EchoLoop evaluation layer.

These enums are the single source of truth for failure categories,
severity levels, evaluation status and review status. Keeping them in one
place prevents stringly-typed drift between the judge, scoring, confidence,
failure-detection and regression components.
"""

from __future__ import annotations

from enum import Enum


#: Semantic rank for severity ordering. Kept at module scope because any
#: class-body attribute on an Enum becomes a member, not a plain attribute.
#: ``none`` (no severity) sits below every real severity.
_SEVERITY_RANK: dict[str, int] = {
    "none": -1,
    "low": 0,
    "medium": 1,
    "high": 2,
    "critical": 3,
}


class PerformanceCategory(str, Enum):
    """Performance band derived deterministically from the overall score.

    Ordered excellent -> critical. The scoring engine classifies an overall
    score into exactly one band using configurable lower-bound thresholds.
    """

    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    CRITICAL = "critical"


class ConfidenceLevel(str, Enum):
    """Band describing how reliable an evaluation is (0-1 confidence).

    Used by the Confidence Engine to label the aggregated evaluation
    confidence. Lower bounds are configurable via ConfidenceConfig.
    """

    VERY_HIGH = "very_high"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    VERY_LOW = "very_low"


class ReviewDecisionType(str, Enum):
    """What to do with an evaluation when the evaluator may be wrong.

    ACCEPT: evaluation is sufficiently reliable.
    HUMAN_REVIEW: a human should inspect the case.
    RE_EVALUATE: run another evaluation pass before deciding.
    INSUFFICIENT_EVIDENCE: not enough information to evaluate reliably.
    ESCALATE: potentially high-risk/ambiguous, requires higher-level handling.
    """

    ACCEPT = "accept"
    HUMAN_REVIEW = "human_review"
    RE_EVALUATE = "re_evaluate"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    ESCALATE = "escalate"


class ReviewTrigger(str, Enum):
    """Reason the handle-being-wrong engine escalated an evaluation."""

    LOW_EVALUATION_CONFIDENCE = "low_evaluation_confidence"
    JUDGE_EVIDENCE_CONFLICT = "judge_evidence_conflict"
    EXPECTED_ACTUAL_CONFLICT = "expected_actual_conflict"
    MISSING_CRITICAL_CONTEXT = "missing_critical_context"
    FAILURE_CLASSIFICATION_UNCERTAIN = "failure_classification_uncertain"
    MULTIPLE_FAILURES = "multiple_failures"
    SCORE_EVIDENCE_CONFLICT = "score_evidence_conflict"
    JUDGE_SCORE_ANOMALY = "judge_score_anomaly"
    AMBIGUOUS_EXPECTATION = "ambiguous_expectation"
    HIGH_IMPACT_FAILURE = "high_impact_failure"


#: Semantic rank for review priority. Module scope so it does not become an enum member.
_REVIEW_PRIORITY_RANK: dict[str, int] = {"low": 0, "medium": 1, "high": 2, "critical": 3}


class ReviewPriority(str, Enum):
    """Priority of a human-review case (configurable per trigger)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, ReviewPriority):
            return NotImplemented
        return _REVIEW_PRIORITY_RANK[self.value] < _REVIEW_PRIORITY_RANK[other.value]

    def __le__(self, other: object) -> bool:
        if not isinstance(other, ReviewPriority):
            return NotImplemented
        return _REVIEW_PRIORITY_RANK[self.value] <= _REVIEW_PRIORITY_RANK[other.value]

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, ReviewPriority):
            return NotImplemented
        return _REVIEW_PRIORITY_RANK[self.value] > _REVIEW_PRIORITY_RANK[other.value]

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, ReviewPriority):
            return NotImplemented
        return _REVIEW_PRIORITY_RANK[self.value] >= _REVIEW_PRIORITY_RANK[other.value]


class FailureType(str, Enum):
    """Category of failure detected in an agent response.

    Values are deliberately stable strings so they can be persisted in a
    database or serialized to JSON without version coupling. ``NONE`` means
    no failure; ``UNKNOWN_FAILURE`` is used when a failure clearly exists but
    no supported category confidently explains it.
    """

    NONE = "none"
    INCORRECT_ANSWER = "incorrect_answer"
    CONTEXT_LOSS = "context_loss"
    HALLUCINATION = "hallucination"
    INCOMPLETE_RESPONSE = "incomplete_response"
    RECOVERY_FAILURE = "recovery_failure"
    WRONG_ACTION = "wrong_action"
    POLICY_VIOLATION = "policy_violation"
    INCONSISTENT_RESPONSE = "inconsistent_response"
    LOW_CONFIDENCE = "low_confidence"
    JUDGE_DISAGREEMENT = "judge_disagreement"
    UNKNOWN_FAILURE = "unknown_failure"


class Severity(str, Enum):
    """Severity of an evaluation outcome or failure.

    Semantically ordered none -> critical. Comparisons such as
    ``severity >= Severity.HIGH`` are valid and compare semantically,
    not alphabetically (a plain ``str`` enum would order "high" < "medium").
    ``NONE`` is used by the scoring engine when the score-based severity is
    zero; the failure detector (Module 5) may still assign a real severity.
    """

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Severity):
            return NotImplemented
        return self._rank() < other._rank()

    def __le__(self, other: object) -> bool:
        if not isinstance(other, Severity):
            return NotImplemented
        return self._rank() <= other._rank()

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, Severity):
            return NotImplemented
        return self._rank() > other._rank()

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, Severity):
            return NotImplemented
        return self._rank() >= other._rank()

    def _rank(self) -> int:
        return _SEVERITY_RANK[self.value]


class EvaluationStatus(str, Enum):
    """Overall decision for an evaluation.

    PASS/FAIL are used by the scoring engine. The richer states are assigned
    by Module 9's EvaluationService after review/error orchestration.
    """

    PASS = "pass"
    FAIL = "fail"
    REVIEW_REQUIRED = "review_required"
    RE_EVALUATION_REQUIRED = "re_evaluation_required"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    ESCALATED = "escalated"
    ERROR = "error"


class ReviewStatus(str, Enum):
    """Lifecycle state of a human review case."""

    PENDING = "pending"
    RESOLVED = "resolved"
    ESCALATED = "escalated"
