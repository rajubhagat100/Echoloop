"""Aggregate metric and dimension comparison helpers for Module 8."""

from __future__ import annotations

from model.schemas import DimensionChange, DimensionChangeStatus, MetricComparison, TestRunResult
from model.schemas.dimensions import DIMENSIONS

from .config import RegressionConfig


def compare_metric(baseline: float, candidate: float) -> MetricComparison:
    """Return candidate-baseline comparison with stable floating-point rounding."""

    return MetricComparison(baseline=baseline, candidate=candidate, change=round(candidate - baseline, 10))


def compare_dimensions(
    baseline_run: TestRunResult,
    candidate_run: TestRunResult,
    config: RegressionConfig,
) -> dict[str, DimensionChange]:
    """Compare all five judge dimensions using the configured status tolerance."""

    changes: dict[str, DimensionChange] = {}
    for dimension in DIMENSIONS:
        baseline = baseline_run.dimension_averages.get(dimension, 0.0)
        candidate = candidate_run.dimension_averages.get(dimension, 0.0)
        change = round(candidate - baseline, 10)
        if change > config.dimension_change_tolerance:
            status = DimensionChangeStatus.IMPROVED
        elif change < -config.dimension_change_tolerance:
            status = DimensionChangeStatus.REGRESSED
        else:
            status = DimensionChangeStatus.UNCHANGED
        changes[dimension] = DimensionChange(
            baseline=baseline,
            candidate=candidate,
            change=change,
            status=status,
        )
    return changes


def low_confidence_rate(run: TestRunResult, threshold: float) -> float:
    """Fraction of tests below the configured confidence threshold."""

    if not run.results:
        return 0.0
    low_count = sum(1 for result in run.results if (result.confidence or 0.0) < threshold)
    return round(low_count / len(run.results), 10)
