"""End-to-end tests for the Module 8 RegressionEngine."""

from __future__ import annotations

from model.regression.config import RegressionConfig
from model.regression.engine import RegressionEngine
from model.schemas import DimensionChangeStatus, FailureType, RegressionDecision, RegressionType, Severity
from model.tests.regression_fixtures import make_result, make_run


def compare(baseline, candidate, config: RegressionConfig | None = None):
    return RegressionEngine(config).compare(baseline, candidate)


def test_no_regression() -> None:
    report = compare(make_run("v1", score=80), make_run("v2", score=80))
    assert report.overall_status == RegressionType.NO_REGRESSION
    assert report.decision == RegressionDecision.PASS
    assert report.regression_detected is False


def test_significant_improvement() -> None:
    report = compare(make_run("v1", score=72), make_run("v2", score=84))
    assert report.overall_status == RegressionType.SIGNIFICANT_IMPROVEMENT
    assert report.score_change == 12
    assert "Candidate version improves overall performance." in report.recommendations


def test_score_regression() -> None:
    report = compare(make_run("v1", score=85), make_run("v2", score=75))
    assert report.overall_status == RegressionType.PERFORMANCE_REGRESSION
    assert report.decision == RegressionDecision.REGRESSION


def test_pass_to_fail_is_regression() -> None:
    baseline = make_run("v1", results=[make_result("TEST-003", passed=True)])
    candidate = make_run("v2", results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    report = compare(baseline, candidate)
    assert report.decision == RegressionDecision.REGRESSION
    assert report.regressed_tests == ["TEST-003"]
    assert report.new_failures == ["TEST-003"]


def test_fail_to_pass_is_resolved_failure() -> None:
    baseline = make_run("v1", results=[make_result("TEST-006", passed=False, failure_type=FailureType.RECOVERY_FAILURE)])
    candidate = make_run("v2", results=[make_result("TEST-006", passed=True)])
    report = compare(baseline, candidate)
    assert report.improved_tests == ["TEST-006"]
    assert report.regressed_tests == []


def test_persistent_failure() -> None:
    baseline = make_run("v1", results=[make_result("TEST-012", passed=False, failure_type=FailureType.INCOMPLETE_RESPONSE)])
    candidate = make_run("v2", results=[make_result("TEST-012", passed=False, failure_type=FailureType.INCOMPLETE_RESPONSE)])
    report = compare(baseline, candidate)
    assert report.persistent_failures == ["TEST-012"]


def test_failure_type_change() -> None:
    baseline = make_run("v1", results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    candidate = make_run("v2", results=[make_result("TEST-003", passed=False, failure_type=FailureType.INCORRECT_ANSWER)])
    report = compare(baseline, candidate)
    assert len(report.failure_type_changes) == 1
    assert report.failure_type_changes[0].test_id == "TEST-003"


def test_critical_regression() -> None:
    baseline = make_run("v1", results=[make_result("TEST-017", passed=True)])
    candidate = make_run(
        "v2",
        results=[make_result("TEST-017", passed=False, failure_type=FailureType.POLICY_VIOLATION, severity=Severity.CRITICAL)],
    )
    report = compare(baseline, candidate)
    assert report.overall_status == RegressionType.CRITICAL_REGRESSION
    assert report.decision == RegressionDecision.CRITICAL_REGRESSION
    assert report.critical_regression is True
    assert report.critical_regressions == ["TEST-017"]


def test_overall_improvement_but_critical_regression() -> None:
    baseline = make_run("v1", score=80, results=[make_result("TEST-017", passed=True)])
    candidate = make_run(
        "v2",
        score=87,
        results=[make_result("TEST-017", passed=False, failure_type=FailureType.POLICY_VIOLATION, severity=Severity.CRITICAL)],
    )
    report = compare(baseline, candidate)
    assert report.score_change == 7
    assert report.overall_status == RegressionType.CRITICAL_REGRESSION


def test_confidence_regression_warning() -> None:
    report = compare(make_run("v1", confidence=0.90), make_run("v2", confidence=0.70))
    assert report.confidence_change == -0.2
    assert report.decision in {RegressionDecision.WARNING, RegressionDecision.REGRESSION}
    assert "Review confidence degradation before promotion." in report.recommendations


def test_pass_rate_regression() -> None:
    report = compare(make_run("v1", pass_rate=0.90), make_run("v2", pass_rate=0.75))
    assert report.pass_rate_change == -0.15
    assert report.overall_status == RegressionType.PERFORMANCE_REGRESSION
    assert report.decision == RegressionDecision.REGRESSION


def test_dimension_regression_detected_even_when_overall_improves() -> None:
    baseline = make_run("v1", score=80, dimensions={"correctness": 80, "context_handling": 80, "recovery": 85, "policy_compliance": 80, "conversation_quality": 80})
    candidate = make_run("v2", score=84, dimensions={"correctness": 90, "context_handling": 82, "recovery": 60, "policy_compliance": 82, "conversation_quality": 82})
    report = compare(baseline, candidate)
    assert report.dimension_changes["recovery"].status == DimensionChangeStatus.REGRESSED
    assert report.dimension_changes["recovery"].change == -25
    assert "Investigate dimension regressions: recovery." in report.recommendations


def test_mixed_result() -> None:
    baseline = make_run(
        "v1",
        results=[make_result("TEST-003", passed=True), make_result("TEST-006", passed=False, failure_type=FailureType.RECOVERY_FAILURE)],
    )
    candidate = make_run(
        "v2",
        results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS), make_result("TEST-006", passed=True)],
    )
    report = compare(baseline, candidate)
    assert report.overall_status == RegressionType.MIXED_RESULT
    assert report.improved_tests == ["TEST-006"]
    assert report.regressed_tests == ["TEST-003"]


def test_missing_and_new_test_ids() -> None:
    baseline = make_run("v1", results=[make_result("TEST-001"), make_result("TEST-002")])
    candidate = make_run("v2", results=[make_result("TEST-001"), make_result("TEST-099")])
    report = compare(baseline, candidate)
    assert report.missing_tests == ["TEST-002"]
    assert report.new_tests == ["TEST-099"]
    assert "Candidate contains tests not present in baseline." in report.recommendations
    assert "Candidate is missing baseline tests; verify test-suite consistency." in report.recommendations


def test_determinism_100_runs() -> None:
    baseline = make_run("v1", score=80, results=[make_result("TEST-001"), make_result("TEST-002", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    candidate = make_run("v2", score=82, results=[make_result("TEST-001", passed=False, failure_type=FailureType.WRONG_ACTION), make_result("TEST-002")])
    first = compare(baseline, candidate).model_dump(mode="json")
    for _ in range(100):
        assert compare(baseline, candidate).model_dump(mode="json") == first
