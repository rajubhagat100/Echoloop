"""Test assertion engine.

Compares the test's EXPECTED evaluation against the ACTUAL pipeline outcome
using meaningful per-field assertions with configurable numeric tolerance.
It never mutates the evaluation - expectations are only for comparison.
"""

from __future__ import annotations

from model.schemas import (
    EvaluationStatus,
    EvaluationTestCase,
    FailureType,
    ReviewDecisionType,
    TestMismatch,
)

from .pipeline import EvaluationOutcome


class TestAssertionEngine:
    """Deterministic expectation comparison for one test case."""

    __test__ = False  # pytest must not collect this as a test class

    def __init__(self, *, score_tolerance: float = 5.0, confidence_tolerance: float = 0.05) -> None:
        self._score_tolerance = score_tolerance
        self._confidence_tolerance = confidence_tolerance

    def check(self, test_case: EvaluationTestCase, outcome: EvaluationOutcome) -> list[TestMismatch]:
        """Return mismatches between expectations and the actual outcome."""

        mismatches: list[TestMismatch] = []
        actual = outcome.evaluation

        self._check_enum(
            mismatches,
            field="status",
            expected=test_case.expected_status,
            actual=actual.status,
        )
        self._check_enum(
            mismatches,
            field="failure_detected",
            expected=test_case.expected_failure_detected,
            actual=outcome.failure.failure_detected,
        )
        self._check_enum(
            mismatches,
            field="failure_type",
            expected=test_case.expected_failure_type,
            actual=outcome.failure.failure_type,
        )
        self._check_enum(
            mismatches,
            field="review_decision",
            expected=test_case.expected_review_decision,
            actual=outcome.review.decision,
        )

        self._check_range(
            mismatches,
            field="score",
            expected_min=test_case.min_score,
            expected_max=test_case.max_score,
            actual=actual.overall_score,
            tolerance=self._score_tolerance,
            unit="points",
        )
        self._check_range(
            mismatches,
            field="confidence",
            expected_min=test_case.min_confidence,
            expected_max=test_case.max_confidence,
            actual=actual.confidence,
            tolerance=self._confidence_tolerance,
            unit="",
        )
        return mismatches

    @staticmethod
    def _check_enum(
        mismatches: list[TestMismatch],
        *,
        field: str,
        expected: object | None,
        actual: object,
    ) -> None:
        if expected is None:
            return
        if actual != expected:
            mismatches.append(
                TestMismatch(
                    field=field,
                    expected=expected.value if isinstance(expected, (FailureType, EvaluationStatus, ReviewDecisionType)) else expected,
                    actual=actual.value if isinstance(actual, (FailureType, EvaluationStatus, ReviewDecisionType)) else actual,
                    reason=(
                        f"Expected {field}='{expected.value}' but received '{actual.value}'."
                        if isinstance(expected, (FailureType, EvaluationStatus, ReviewDecisionType))
                        else f"Expected {field}={expected} but received {actual}."
                    ),
                )
            )

    def _check_range(
        self,
        mismatches: list[TestMismatch],
        *,
        field: str,
        expected_min: float | None,
        expected_max: float | None,
        actual: float,
        tolerance: float,
        unit: str,
    ) -> None:
        if expected_min is not None and actual < expected_min - tolerance:
            mismatches.append(
                TestMismatch(
                    field=field,
                    expected=f">= {expected_min}",
                    actual=actual,
                    reason=f"{field} {actual} is below the expected minimum {expected_min} (tolerance {tolerance}{unit}).",
                )
            )
        if expected_max is not None and actual > expected_max + tolerance:
            mismatches.append(
                TestMismatch(
                    field=field,
                    expected=f"<= {expected_max}",
                    actual=actual,
                    reason=f"{field} {actual} is above the expected maximum {expected_max} (tolerance {tolerance}{unit}).",
                )
            )
