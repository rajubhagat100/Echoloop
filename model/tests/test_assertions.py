"""Tests for the TestAssertionEngine."""

from __future__ import annotations

import asyncio

from model.harness import MockEvaluationPipeline, TestAssertionEngine
from model.harness.pipeline import EvaluationOutcome
from model.schemas import (
    EvaluationStatus,
    EvaluationTestCase,
    FailureType,
    ReviewDecisionType,
)
from model.tests.failure_fixtures import make_input


def run_pipeline(input_override: dict[str, object]) -> EvaluationOutcome:
    pipeline = MockEvaluationPipeline()
    return asyncio.run(pipeline.evaluate(make_input(**input_override)))


def make_case(**overrides: object) -> EvaluationTestCase:
    data: dict[str, object] = {
        "test_id": "TEST-001",
        "name": "test",
        "category": "SUCCESS",
        "user_input": "Sort the list.",
        "expected_behavior": "Return the sorted list.",
        "expected_result": "[1,2,3]",
        "actual_response": "Here is [1,2,3].",
        "scenario": "success",
        "expected_failure_type": None,
        "expected_status": None,
        "expected_review_decision": None,
    }
    data.update(overrides)
    return EvaluationTestCase(**data)


class TestAssertionBasics:
    def test_no_mismatches_when_clean(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(
            expected_failure_type=None,
            expected_status="pass",
            expected_review_decision="accept",
            expected_failure_detected=False,
            min_score=60,
        )
        assert TestAssertionEngine().check(case, outcome) == []

    def test_failure_type_mismatch(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(expected_failure_type="context_loss")
        mismatches = TestAssertionEngine().check(case, outcome)
        assert len(mismatches) == 1
        assert mismatches[0].field == "failure_type"
        assert mismatches[0].expected == "context_loss"
        assert mismatches[0].actual == "none"

    def test_review_decision_mismatch(self) -> None:
        outcome = run_pipeline({"scenario": "low-confidence"})
        case = make_case(scenario="low-confidence", expected_review_decision="escalate")
        mismatches = TestAssertionEngine().check(case, outcome)
        assert any(m.field == "review_decision" for m in mismatches)

    def test_status_mismatch(self) -> None:
        outcome = run_pipeline({"scenario": "incorrect-answer"})
        case = make_case(expected_status="pass")
        mismatches = TestAssertionEngine().check(case, outcome)
        assert any(m.field == "status" for m in mismatches)

    def test_failure_detected_mismatch(self) -> None:
        outcome = run_pipeline({"scenario": "incorrect-answer"})
        case = make_case(expected_failure_detected=False)
        mismatches = TestAssertionEngine().check(case, outcome)
        assert any(m.field == "failure_detected" for m in mismatches)


class TestTolerance:
    def test_score_within_tolerance_passes(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        # success overall is ~93.5; require min 90 with tolerance 5 -> 85 floor
        case = make_case(min_score=90)
        assert TestAssertionEngine(score_tolerance=5).check(case, outcome) == []

    def test_score_outside_tolerance_fails(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(min_score=99)
        mismatches = TestAssertionEngine(score_tolerance=5).check(case, outcome)
        assert any(m.field == "score" for m in mismatches)

    def test_score_max(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(max_score=60)
        mismatches = TestAssertionEngine(score_tolerance=5).check(case, outcome)
        assert any(m.field == "score" for m in mismatches)
        assert mismatches[0].reason.startswith("score")

    def test_confidence_tolerance(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(min_confidence=0.80)
        assert TestAssertionEngine(confidence_tolerance=0.05).check(case, outcome) == []


class TestMismatchDetails:
    def test_mismatch_has_expected_actual_reason(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(expected_failure_type="hallucination")
        mismatch = TestAssertionEngine().check(case, outcome)[0]
        assert mismatch.field == "failure_type"
        assert mismatch.expected is not None
        assert mismatch.actual is not None
        assert "Expected failure_type" in mismatch.reason

    def test_none_expected_skips_check(self) -> None:
        outcome = run_pipeline({"scenario": "success"})
        case = make_case(expected_failure_type=None, expected_status=None, expected_review_decision=None)
        assert TestAssertionEngine().check(case, outcome) == []
