"""Tests for aggregate metrics computation."""

from __future__ import annotations

from model.harness import compute_run_summary
from model.schemas import (
    EvaluationTestResult,
    FailureType,
    ReviewDecisionType,
    Severity,
)


def make_result(
    test_id: str,
    *,
    passed: bool,
    score: float,
    confidence: float,
    failure_detected: bool = False,
    failure_type: FailureType | None = None,
    severity: Severity | None = None,
    review_decision: ReviewDecisionType | None = None,
    error: str | None = None,
) -> EvaluationTestResult:
    return EvaluationTestResult(
        test_id=test_id,
        test_name=test_id,
        passed=passed,
        score=score,
        confidence=confidence,
        failure_detected=failure_detected,
        failure_type=failure_type,
        severity=severity,
        review_decision=review_decision,
        error=error,
    )


def sample_results() -> list[EvaluationTestResult]:
    return [
        make_result("TEST-001", passed=True, score=90, confidence=0.9, review_decision=ReviewDecisionType.ACCEPT),
        make_result("TEST-002", passed=True, score=80, confidence=0.8, failure_detected=True, failure_type=FailureType.INCORRECT_ANSWER, severity=Severity.MEDIUM, review_decision=ReviewDecisionType.RE_EVALUATE),
        make_result("TEST-003", passed=False, score=50, confidence=0.6, failure_detected=True, failure_type=FailureType.CONTEXT_LOSS, severity=Severity.HIGH, review_decision=ReviewDecisionType.HUMAN_REVIEW),
        make_result("TEST-004", passed=True, score=70, confidence=0.7, failure_detected=True, failure_type=FailureType.POLICY_VIOLATION, severity=Severity.CRITICAL, review_decision=ReviewDecisionType.ESCALATE),
        make_result("TEST-005", passed=False, score=0, confidence=0.0, error="boom"),
    ]


class TestRunMetrics:
    def test_counts(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.total_tests == 5
        assert summary.passed_tests == 3
        assert summary.failed_tests == 2
        assert summary.execution_errors == 1
        assert summary.pass_rate == 0.6

    def test_score_aggregates(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.average_score == 58.0  # (90+80+50+70+0)/5
        assert summary.min_score == 0.0
        assert summary.max_score == 90.0
        assert summary.median_score == 70.0

    def test_confidence_aggregates(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.average_confidence == 0.6
        assert summary.min_confidence == 0.0

    def test_failure_and_review_rates(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.failure_rate == 0.6  # 3 of 5
        assert summary.review_rate == 0.6  # RE_EVALUATE, HUMAN_REVIEW, ESCALATE (not ACCEPT)

    def test_review_type_rates(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.re_evaluation_rate == 0.2
        assert summary.human_review_rate == 0.2
        assert summary.escalation_rate == 0.2
        assert summary.insufficient_evidence_rate == 0.0


class TestDistributions:
    def test_failure_distribution(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.failure_distribution == {
            "incorrect_answer": 1,
            "context_loss": 1,
            "policy_violation": 1,
        }

    def test_severity_distribution(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert summary.severity_distribution["critical"] == 1
        assert summary.severity_distribution["high"] == 1
        assert summary.severity_distribution["medium"] == 1
        assert summary.severity_distribution["none"] == 2

    def test_dimension_averages(self) -> None:
        from model.schemas import EvaluationResult

        results = [
            EvaluationTestResult(
                test_id="T1",
                passed=True,
                score=80,
                confidence=0.8,
                evaluation=EvaluationResult(
                    evaluation_id="e1",
                    call_id="c1",
                    agent_version="v1",
                    dimension_scores={"correctness": 90.0, "context_handling": 70.0, "recovery": 80.0, "policy_compliance": 60.0, "conversation_quality": 50.0},
                    overall_score=80,
                    status="pass",
                    confidence=0.8,
                ),
            ),
            EvaluationTestResult(
                test_id="T2",
                passed=True,
                score=90,
                confidence=0.9,
                evaluation=EvaluationResult(
                    evaluation_id="e2",
                    call_id="c2",
                    agent_version="v1",
                    dimension_scores={"correctness": 70.0, "context_handling": 90.0, "recovery": 60.0, "policy_compliance": 100.0, "conversation_quality": 70.0},
                    overall_score=90,
                    status="pass",
                    confidence=0.9,
                ),
            ),
        ]
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=results)
        assert summary.dimension_averages["correctness"] == 80.0
        assert summary.dimension_averages["context_handling"] == 80.0
        assert summary.dimension_averages["policy_compliance"] == 80.0


class TestErrors:
    def test_errors_listed(self) -> None:
        summary = compute_run_summary(run_id="r1", agent_version="v1", results=sample_results())
        assert len(summary.errors) == 1
        assert summary.errors[0].test_id == "TEST-005"

    def test_empty_run(self) -> None:
        summary = compute_run_summary(run_id="r0", agent_version="v1", results=[])
        assert summary.total_tests == 0
        assert summary.pass_rate == 0.0
        assert summary.average_score == 0.0
