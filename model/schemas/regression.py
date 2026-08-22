"""Contracts for agent-version regression evaluation (Module 8)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .common import FailureType, Severity
from .dimensions import DIMENSIONS


class DimensionChangeStatus(str, Enum):
    """Direction of a candidate-vs-baseline dimension score change."""

    IMPROVED = "improved"
    REGRESSED = "regressed"
    UNCHANGED = "unchanged"


class RegressionType(str, Enum):
    """Overall classification of a regression comparison."""

    NO_REGRESSION = "no_regression"
    PERFORMANCE_REGRESSION = "performance_regression"
    TEST_REGRESSION = "test_regression"
    NEW_FAILURE = "new_failure"
    CRITICAL_REGRESSION = "critical_regression"
    MIXED_RESULT = "mixed_result"
    IMPROVEMENT = "improvement"
    SIGNIFICANT_IMPROVEMENT = "significant_improvement"


class RegressionDecision(str, Enum):
    """Promotion decision derived from risk analysis."""

    PASS = "pass"
    WARNING = "warning"
    REGRESSION = "regression"
    CRITICAL_REGRESSION = "critical_regression"


class TestChangeStatus(str, Enum):
    """Test-level transition between baseline and candidate runs."""

    PASS_TO_PASS = "pass_to_pass"
    PASS_TO_FAIL = "pass_to_fail"
    FAIL_TO_PASS = "fail_to_pass"
    FAIL_TO_FAIL = "fail_to_fail"
    MISSING_IN_CANDIDATE = "missing_in_candidate"
    NEW_TEST = "new_test"


TestChangeStatus.__test__ = False


class AgentVersion(BaseModel):
    """Metadata describing the agent build being compared."""

    version: str = Field(min_length=1, description="Required version identifier; semantic versioning is not required.")
    commit_hash: str | None = None
    build_id: str | None = None
    model_name: str | None = None
    model_provider: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class MetricComparison(BaseModel):
    """Numeric candidate-baseline comparison for an aggregate metric."""

    baseline: float
    candidate: float
    change: float = Field(description="candidate - baseline")


class DimensionChange(BaseModel):
    """Per-dimension score comparison."""

    baseline: float = Field(ge=0.0, le=100.0)
    candidate: float = Field(ge=0.0, le=100.0)
    change: float
    status: DimensionChangeStatus


class TestComparison(BaseModel):
    """Comparison for one test_id matched across runs."""

    test_id: str = Field(min_length=1)
    baseline_passed: bool | None = None
    candidate_passed: bool | None = None
    transition: TestChangeStatus
    baseline_score: float | None = None
    candidate_score: float | None = None
    score_change: float | None = None
    baseline_failure: FailureType | None = None
    candidate_failure: FailureType | None = None
    baseline_severity: Severity | None = None
    candidate_severity: Severity | None = None

    __test__ = False


class FailureTypeChange(BaseModel):
    """A persistent failing test whose failure classification changed."""

    test_id: str = Field(min_length=1)
    baseline_failure: FailureType | None = None
    candidate_failure: FailureType | None = None


class RegressionReport(BaseModel):
    """Full deterministic comparison between two Module 7 TestRunResult objects."""

    report_id: str = Field(min_length=1)
    baseline_version: str = Field(min_length=1)
    candidate_version: str = Field(min_length=1)
    baseline_run_id: str = Field(min_length=1)
    candidate_run_id: str = Field(min_length=1)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    baseline_score: float = Field(ge=0.0, le=100.0)
    candidate_score: float = Field(ge=0.0, le=100.0)
    score_change: float

    baseline_pass_rate: float = Field(ge=0.0, le=1.0)
    candidate_pass_rate: float = Field(ge=0.0, le=1.0)
    pass_rate_change: float = Field(description="candidate - baseline in percentage-point units as a 0-1 fraction.")

    baseline_failure_rate: float = Field(ge=0.0, le=1.0)
    candidate_failure_rate: float = Field(ge=0.0, le=1.0)
    failure_rate_change: float

    baseline_confidence: float = Field(ge=0.0, le=1.0)
    candidate_confidence: float = Field(ge=0.0, le=1.0)
    confidence_change: float
    baseline_min_confidence: float = Field(ge=0.0, le=1.0)
    candidate_min_confidence: float = Field(ge=0.0, le=1.0)
    min_confidence_change: float
    baseline_low_confidence_rate: float = Field(ge=0.0, le=1.0)
    candidate_low_confidence_rate: float = Field(ge=0.0, le=1.0)
    low_confidence_rate_change: float

    baseline_review_rate: float = Field(ge=0.0, le=1.0)
    candidate_review_rate: float = Field(ge=0.0, le=1.0)
    review_rate_change: float
    baseline_human_review_rate: float = Field(ge=0.0, le=1.0)
    candidate_human_review_rate: float = Field(ge=0.0, le=1.0)
    human_review_rate_change: float
    baseline_re_evaluation_rate: float = Field(ge=0.0, le=1.0)
    candidate_re_evaluation_rate: float = Field(ge=0.0, le=1.0)
    re_evaluation_rate_change: float
    baseline_escalation_rate: float = Field(ge=0.0, le=1.0)
    candidate_escalation_rate: float = Field(ge=0.0, le=1.0)
    escalation_rate_change: float

    overall_status: RegressionType
    decision: RegressionDecision
    regression_detected: bool
    critical_regression: bool

    improved_tests: list[str] = Field(default_factory=list)
    regressed_tests: list[str] = Field(default_factory=list)
    persistent_failures: list[str] = Field(default_factory=list)
    new_failures: list[str] = Field(default_factory=list)
    new_tests: list[str] = Field(default_factory=list)
    missing_tests: list[str] = Field(default_factory=list)
    critical_regressions: list[str] = Field(default_factory=list)
    failure_type_changes: list[FailureTypeChange] = Field(default_factory=list)
    dimension_changes: dict[str, DimensionChange] = Field(default_factory=dict)
    test_changes: list[TestComparison] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class VersionResult(BaseModel):
    """Aggregate evaluation summary for a single agent version.

    Kept for compatibility with earlier modules/tests.
    """

    agent_version: str = Field(min_length=1)
    overall_score: float = Field(ge=0.0, le=100.0)
    dimension_scores: dict[str, float] = Field(description="Average per-dimension scores for this version (0-100).")
    failure_rate: float = Field(ge=0.0, le=1.0, description="Fraction of evaluations that failed.")
    confidence: float = Field(ge=0.0, le=1.0, description="Average evaluation confidence (0-1).")

    def to_dimension_scores(self) -> dict[str, float]:
        """Return dimension scores keyed consistently, defaulting missing ones to 0.0."""
        return {name: self.dimension_scores.get(name, 0.0) for name in DIMENSIONS}


class RegressionResult(BaseModel):
    """Legacy score-only comparison between a baseline and candidate version."""

    baseline_version: str = Field(min_length=1)
    candidate_version: str = Field(min_length=1)
    baseline_score: float = Field(ge=0.0, le=100.0)
    candidate_score: float = Field(ge=0.0, le=100.0)
    improvement: float = Field(description="candidate_score - baseline_score.")
    regression_detected: bool = Field(description="True when candidate materially underperforms the baseline.")
    unchanged_performance: bool = Field(description="True when the candidate is within the tolerance band of the baseline.")
    dimension_deltas: dict[str, float] = Field(description="Per-dimension candidate - baseline deltas.")
    new_failures: list[FailureType] = Field(default_factory=list, description="Failure types present in the candidate but not baseline.")
    resolved_failures: list[FailureType] = Field(default_factory=list, description="Failure types resolved in the candidate.")
