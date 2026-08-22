"""Helpers for deterministic regression-engine tests."""

from __future__ import annotations

from datetime import datetime, timezone

from model.schemas import EvaluationTestResult, FailureType, ReviewDecisionType, Severity, TestRunResult
from model.schemas.dimensions import DIMENSIONS

FIXED_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


def make_result(
    test_id: str,
    *,
    passed: bool = True,
    score: float = 80.0,
    confidence: float = 0.8,
    failure_type: FailureType | None = None,
    severity: Severity | None = Severity.NONE,
    review_decision: ReviewDecisionType | None = ReviewDecisionType.ACCEPT,
) -> EvaluationTestResult:
    return EvaluationTestResult(
        test_id=test_id,
        test_name=test_id,
        passed=passed,
        score=score,
        confidence=confidence,
        failure_detected=failure_type is not None and failure_type != FailureType.NONE,
        failure_type=failure_type,
        severity=severity,
        review_decision=review_decision,
    )


def make_run(
    version: str,
    *,
    run_id: str | None = None,
    score: float = 80.0,
    confidence: float = 0.8,
    min_confidence: float | None = None,
    pass_rate: float | None = None,
    failure_rate: float | None = None,
    review_rate: float | None = None,
    human_review_rate: float = 0.0,
    re_evaluation_rate: float = 0.0,
    escalation_rate: float = 0.0,
    dimensions: dict[str, float] | None = None,
    results: list[EvaluationTestResult] | None = None,
) -> TestRunResult:
    results = results or [make_result("TEST-001", passed=True, score=score, confidence=confidence)]
    total = len(results)
    passed = sum(1 for result in results if result.passed)
    detected_failures = sum(1 for result in results if result.failure_detected)
    review_count = sum(1 for result in results if result.review_decision and result.review_decision != ReviewDecisionType.ACCEPT)
    return TestRunResult(
        run_id=run_id or f"run-{version}",
        agent_version=version,
        started_at=FIXED_TIME,
        completed_at=FIXED_TIME,
        total_tests=total,
        passed_tests=passed,
        failed_tests=total - passed,
        execution_errors=0,
        pass_rate=pass_rate if pass_rate is not None else round(passed / total, 10),
        average_score=score,
        median_score=score,
        min_score=min((result.score or 0.0) for result in results),
        max_score=max((result.score or 0.0) for result in results),
        average_confidence=confidence,
        min_confidence=min_confidence if min_confidence is not None else min((result.confidence or 0.0) for result in results),
        failure_rate=failure_rate if failure_rate is not None else round(detected_failures / total, 10),
        review_rate=review_rate if review_rate is not None else round(review_count / total, 10),
        human_review_rate=human_review_rate,
        re_evaluation_rate=re_evaluation_rate,
        escalation_rate=escalation_rate,
        insufficient_evidence_rate=0.0,
        failure_distribution={},
        severity_distribution={},
        dimension_averages=dimensions or {dimension: score for dimension in DIMENSIONS},
        results=results,
        errors=[],
    )
