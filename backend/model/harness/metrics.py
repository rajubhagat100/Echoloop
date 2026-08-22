"""Aggregate metrics for a harness run.

Pure functions: compute pass/fail rates, score/confidence aggregates,
failure and severity distributions, per-dimension averages and review-type
rates from a list of EvaluationTestResult objects.
"""

from __future__ import annotations

import statistics
from collections import Counter
from datetime import datetime, timezone

from model.schemas import (
    EvaluationTestResult,
    FailureType,
    ReviewDecisionType,
    Severity,
    TestError,
    TestRunResult,
)
from model.schemas.dimensions import DIMENSIONS


def _rate(count: int, total: int) -> float:
    return round(count / total, 4) if total else 0.0


def _mean(values: list[float]) -> float:
    return round(statistics.fmean(values), 2) if values else 0.0


def compute_run_summary(
    *,
    run_id: str,
    agent_version: str,
    results: list[EvaluationTestResult],
    started_at: datetime | None = None,
    completed_at: datetime | None = None,
) -> TestRunResult:
    """Aggregate per-test results into the run-level summary."""

    total = len(results)
    passed = sum(1 for result in results if result.passed)
    failed = total - passed
    execution_errors = sum(1 for result in results if result.error is not None)

    scores = [result.score for result in results if result.score is not None]
    confidences = [result.confidence for result in results if result.confidence is not None]
    failures = [result for result in results if result.failure_detected]

    reviews = [result for result in results if result.review_decision is not None and result.review_decision != ReviewDecisionType.ACCEPT]

    failure_counts = Counter(
        result.failure_type.value if result.failure_type is not None else FailureType.NONE.value
        for result in failures
    )
    severity_counts: Counter[str] = Counter(
        result.severity.value if result.severity is not None else Severity.NONE.value for result in results
    )

    dimension_averages: dict[str, float] = {}
    for dim in DIMENSIONS:
        values = [
            result.evaluation.dimension_scores[dim]
            for result in results
            if result.evaluation is not None and dim in result.evaluation.dimension_scores
        ]
        dimension_averages[dim] = _mean(values)

    errors = [
        TestError(test_id=result.test_id, error=result.error or "", execution_time_ms=result.execution_time_ms)
        for result in results
        if result.error is not None
    ]

    return TestRunResult(
        run_id=run_id,
        agent_version=agent_version,
        started_at=started_at or datetime.now(timezone.utc),
        completed_at=completed_at or datetime.now(timezone.utc),
        total_tests=total,
        passed_tests=passed,
        failed_tests=failed,
        execution_errors=execution_errors,
        pass_rate=_rate(passed, total),
        average_score=_mean(scores),
        median_score=round(statistics.median(scores), 2) if scores else 0.0,
        min_score=min(scores) if scores else 0.0,
        max_score=max(scores) if scores else 0.0,
        average_confidence=_mean(confidences),
        min_confidence=min(confidences) if confidences else 0.0,
        failure_rate=_rate(len(failures), total),
        review_rate=_rate(len(reviews), total),
        human_review_rate=_rate(_count_decision(results, ReviewDecisionType.HUMAN_REVIEW), total),
        re_evaluation_rate=_rate(_count_decision(results, ReviewDecisionType.RE_EVALUATE), total),
        escalation_rate=_rate(_count_decision(results, ReviewDecisionType.ESCALATE), total),
        insufficient_evidence_rate=_rate(_count_decision(results, ReviewDecisionType.INSUFFICIENT_EVIDENCE), total),
        failure_distribution=dict(sorted(failure_counts.items())),
        severity_distribution=dict(sorted(severity_counts.items())),
        dimension_averages=dimension_averages,
        results=results,
        errors=errors,
    )


def _count_decision(results: list[EvaluationTestResult], decision: ReviewDecisionType) -> int:
    return sum(1 for result in results if result.review_decision == decision)
