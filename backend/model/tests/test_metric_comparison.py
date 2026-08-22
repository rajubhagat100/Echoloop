"""Tests for aggregate metric and dimension comparison."""

from __future__ import annotations

from model.regression.comparison import compare_dimensions, compare_metric, low_confidence_rate
from model.regression.config import RegressionConfig
from model.schemas import DimensionChangeStatus
from model.tests.regression_fixtures import make_result, make_run


def test_score_change() -> None:
    comparison = compare_metric(72.0, 84.0)
    assert comparison.baseline == 72.0
    assert comparison.candidate == 84.0
    assert comparison.change == 12.0


def test_pass_rate_change_is_percentage_points() -> None:
    comparison = compare_metric(0.80, 0.90)
    assert comparison.change == 0.10


def test_failure_rate_improvement_is_negative_change() -> None:
    comparison = compare_metric(0.30, 0.15)
    assert comparison.change == -0.15


def test_confidence_change() -> None:
    comparison = compare_metric(0.72, 0.84)
    assert comparison.change == 0.12


def test_low_confidence_rate() -> None:
    run = make_run(
        "v1",
        results=[
            make_result("TEST-001", confidence=0.8),
            make_result("TEST-002", confidence=0.6),
            make_result("TEST-003", confidence=0.5),
        ],
    )
    assert low_confidence_rate(run, 0.7) == 0.6666666667


def test_dimension_statuses() -> None:
    baseline = make_run("v1", dimensions={"correctness": 72, "context_handling": 68, "recovery": 85, "policy_compliance": 91, "conversation_quality": 79})
    candidate = make_run("v2", dimensions={"correctness": 84, "context_handling": 68.2, "recovery": 60, "policy_compliance": 93, "conversation_quality": 79.4})
    changes = compare_dimensions(baseline, candidate, RegressionConfig())
    assert changes["correctness"].status == DimensionChangeStatus.IMPROVED
    assert changes["recovery"].status == DimensionChangeStatus.REGRESSED
    assert changes["context_handling"].status == DimensionChangeStatus.UNCHANGED
