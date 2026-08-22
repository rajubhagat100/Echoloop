"""Deterministic risk analysis for regression reports."""

from __future__ import annotations

from model.schemas import (
    DimensionChange,
    DimensionChangeStatus,
    RegressionDecision,
    RegressionType,
    TestChangeStatus,
    TestComparison,
)

from .config import RegressionConfig


def find_critical_regressions(comparisons: list[TestComparison], config: RegressionConfig) -> list[str]:
    """Return existing tests where the candidate introduced a critical failure."""

    critical: list[str] = []
    for comparison in comparisons:
        if comparison.transition == TestChangeStatus.NEW_TEST:
            continue
        candidate_critical = _is_critical(comparison.candidate_failure, comparison.candidate_severity, config)
        baseline_critical = _is_critical(comparison.baseline_failure, comparison.baseline_severity, config)
        if candidate_critical and not baseline_critical:
            critical.append(comparison.test_id)
    return critical


def classify_regression(
    *,
    score_change: float,
    pass_rate_change: float,
    failure_rate_change: float,
    confidence_change: float,
    review_rate_change: float,
    dimension_changes: dict[str, DimensionChange],
    improved_tests: list[str],
    regressed_tests: list[str],
    critical_regressions: list[str],
    config: RegressionConfig,
) -> tuple[RegressionType, RegressionDecision]:
    """Apply priority-ordered regression criteria."""

    significant_dimension_regression = any(
        change.status == DimensionChangeStatus.REGRESSED
        and change.change <= -config.dimension_regression_threshold
        for change in dimension_changes.values()
    )
    performance_regression = (
        score_change <= -config.score_regression_threshold
        or pass_rate_change <= -config.pass_rate_regression_threshold
        or failure_rate_change >= config.failure_rate_regression_threshold
    )
    soft_regression = (
        confidence_change <= -config.confidence_regression_threshold
        or review_rate_change >= config.review_rate_regression_threshold
        or significant_dimension_regression
    )

    if critical_regressions:
        return RegressionType.CRITICAL_REGRESSION, RegressionDecision.CRITICAL_REGRESSION
    if regressed_tests and improved_tests:
        return RegressionType.MIXED_RESULT, RegressionDecision.REGRESSION
    if regressed_tests:
        return RegressionType.NEW_FAILURE, RegressionDecision.REGRESSION
    if performance_regression:
        return RegressionType.PERFORMANCE_REGRESSION, RegressionDecision.REGRESSION
    if soft_regression:
        return RegressionType.MIXED_RESULT, RegressionDecision.WARNING
    if score_change >= config.significant_improvement_threshold:
        return RegressionType.SIGNIFICANT_IMPROVEMENT, RegressionDecision.PASS
    if score_change >= config.improvement_threshold or improved_tests or pass_rate_change > 0 or failure_rate_change < 0:
        return RegressionType.IMPROVEMENT, RegressionDecision.PASS
    return RegressionType.NO_REGRESSION, RegressionDecision.PASS


def build_recommendations(
    *,
    status: RegressionType,
    regressed_tests: list[str],
    improved_tests: list[str],
    critical_regressions: list[str],
    missing_tests: list[str],
    new_tests: list[str],
    failure_type_change_count: int,
    confidence_change: float,
    review_rate_change: float,
    dimension_changes: dict[str, DimensionChange],
    config: RegressionConfig,
) -> list[str]:
    """Generate deterministic operational recommendations."""

    recommendations: list[str] = []
    significant_dimension_regressions = [
        name
        for name, change in dimension_changes.items()
        if change.status == DimensionChangeStatus.REGRESSED and change.change <= -config.dimension_regression_threshold
    ]
    if critical_regressions:
        recommendations.append("Do not promote candidate version until critical regression is resolved.")
    if regressed_tests:
        recommendations.append("Review newly failing tests before deployment.")
    if regressed_tests and improved_tests:
        recommendations.append("Investigate regressed tests despite overall improvement.")
    if status in {RegressionType.IMPROVEMENT, RegressionType.SIGNIFICANT_IMPROVEMENT} and not regressed_tests:
        recommendations.append("Candidate version improves overall performance.")
    if status == RegressionType.PERFORMANCE_REGRESSION:
        recommendations.append("Investigate aggregate score, pass-rate, and failure-rate degradation.")
    if confidence_change <= -config.confidence_regression_threshold:
        recommendations.append("Review confidence degradation before promotion.")
    if review_rate_change >= config.review_rate_regression_threshold:
        recommendations.append("Review increased human-review or escalation load.")
    if significant_dimension_regressions:
        joined = ", ".join(significant_dimension_regressions)
        recommendations.append(f"Investigate dimension regressions: {joined}.")
    if failure_type_change_count:
        recommendations.append("Inspect persistent failures with changed failure classifications.")
    if new_tests:
        recommendations.append("Candidate contains tests not present in baseline.")
    if missing_tests:
        recommendations.append("Candidate is missing baseline tests; verify test-suite consistency.")
    if not recommendations:
        recommendations.append("No meaningful regression detected.")
    return recommendations


def _is_critical(failure, severity, config: RegressionConfig) -> bool:
    return failure in config.critical_failure_types or severity in config.critical_severities
