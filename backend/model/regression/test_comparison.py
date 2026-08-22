"""Test-level comparison matched by test_id, never by list position."""

from __future__ import annotations

from model.schemas import (
    FailureType,
    FailureTypeChange,
    TestChangeStatus,
    TestComparison,
    TestRunResult,
)


def compare_tests(baseline_run: TestRunResult, candidate_run: TestRunResult) -> list[TestComparison]:
    """Compare tests by stable test_id union and classify every transition."""

    baseline_by_id = {result.test_id: result for result in baseline_run.results}
    candidate_by_id = {result.test_id: result for result in candidate_run.results}
    comparisons: list[TestComparison] = []

    for test_id in sorted(set(baseline_by_id) | set(candidate_by_id)):
        baseline = baseline_by_id.get(test_id)
        candidate = candidate_by_id.get(test_id)
        if baseline is None:
            comparisons.append(
                TestComparison(
                    test_id=test_id,
                    baseline_passed=None,
                    candidate_passed=candidate.passed if candidate else None,
                    transition=TestChangeStatus.NEW_TEST,
                    candidate_score=candidate.score if candidate else None,
                    candidate_failure=_normal_failure(candidate.failure_type if candidate else None),
                    candidate_severity=candidate.severity if candidate else None,
                )
            )
            continue
        if candidate is None:
            comparisons.append(
                TestComparison(
                    test_id=test_id,
                    baseline_passed=baseline.passed,
                    candidate_passed=None,
                    transition=TestChangeStatus.MISSING_IN_CANDIDATE,
                    baseline_score=baseline.score,
                    baseline_failure=_normal_failure(baseline.failure_type),
                    baseline_severity=baseline.severity,
                )
            )
            continue

        transition = _transition(baseline.passed, candidate.passed)
        baseline_score = baseline.score
        candidate_score = candidate.score
        score_change = None
        if baseline_score is not None and candidate_score is not None:
            score_change = round(candidate_score - baseline_score, 10)
        comparisons.append(
            TestComparison(
                test_id=test_id,
                baseline_passed=baseline.passed,
                candidate_passed=candidate.passed,
                transition=transition,
                baseline_score=baseline_score,
                candidate_score=candidate_score,
                score_change=score_change,
                baseline_failure=_normal_failure(baseline.failure_type),
                candidate_failure=_normal_failure(candidate.failure_type),
                baseline_severity=baseline.severity,
                candidate_severity=candidate.severity,
            )
        )
    return comparisons


def failure_type_changes(comparisons: list[TestComparison]) -> list[FailureTypeChange]:
    """Find persistent failures whose failure classification changed."""

    changes: list[FailureTypeChange] = []
    for comparison in comparisons:
        if comparison.transition != TestChangeStatus.FAIL_TO_FAIL:
            continue
        if comparison.baseline_failure != comparison.candidate_failure:
            changes.append(
                FailureTypeChange(
                    test_id=comparison.test_id,
                    baseline_failure=comparison.baseline_failure,
                    candidate_failure=comparison.candidate_failure,
                )
            )
    return changes


def _transition(baseline_passed: bool, candidate_passed: bool) -> TestChangeStatus:
    if baseline_passed and candidate_passed:
        return TestChangeStatus.PASS_TO_PASS
    if baseline_passed and not candidate_passed:
        return TestChangeStatus.PASS_TO_FAIL
    if not baseline_passed and candidate_passed:
        return TestChangeStatus.FAIL_TO_PASS
    return TestChangeStatus.FAIL_TO_FAIL


def _normal_failure(failure_type: FailureType | None) -> FailureType | None:
    if failure_type == FailureType.NONE:
        return None
    return failure_type
