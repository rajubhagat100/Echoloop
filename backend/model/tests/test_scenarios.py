"""Tests for the 20 official evaluation scenarios."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.harness import OFFICIAL_TEST_CASES, OFFICIAL_TEST_CASES_BY_ID
from model.schemas import EvaluationTestCase, FailureType

REQUIRED_CATEGORIES = {
    "SUCCESS",
    "INCORRECT_ANSWER",
    "CONTEXT_LOSS",
    "HALLUCINATION",
    "RECOVERY_SUCCESS",
    "RECOVERY_FAILURE",
    "POLICY_VIOLATION",
    "AMBIGUOUS_INPUT",
    "ADVERSARIAL",
    "LOW_CONFIDENCE",
    "INCONSISTENCY",
    "INCOMPLETE_RESPONSE",
    "WRONG_ACTION",
    "REGRESSION",
    "EDGE_CASE",
    "COMBINED_FAILURE",
    "HIGH_SCORE_CRITICAL_FAILURE",
    "EVALUATOR_UNCERTAINTY",
    "JUDGE_DISAGREEMENT",
    "MULTIPLE_FAILURES",
}


class TestOfficialScenarioSet:
    def test_exactly_20_tests(self) -> None:
        assert len(OFFICIAL_TEST_CASES) == 20

    def test_unique_ids(self) -> None:
        ids = [case.test_id for case in OFFICIAL_TEST_CASES]
        assert len(ids) == len(set(ids))

    def test_ids_sequential_test_001_to_020(self) -> None:
        ids = [case.test_id for case in OFFICIAL_TEST_CASES]
        expected = [f"TEST-{i:03d}" for i in range(1, 21)]
        assert sorted(ids) == expected

    def test_all_required_categories_covered(self) -> None:
        categories = {case.category for case in OFFICIAL_TEST_CASES}
        missing = REQUIRED_CATEGORIES - categories
        assert not missing, f"missing categories: {sorted(missing)}"

    def test_lookup_by_id_matches(self) -> None:
        assert set(OFFICIAL_TEST_CASES_BY_ID) == {case.test_id for case in OFFICIAL_TEST_CASES}

    def test_all_enabled(self) -> None:
        assert all(case.enabled for case in OFFICIAL_TEST_CASES)

    def test_all_scenarios_unique(self) -> None:
        scenarios = [case.scenario for case in OFFICIAL_TEST_CASES]
        assert len(scenarios) == len(set(scenarios)), "each test needs a unique scenario key"

    def test_schema_valid_for_all(self) -> None:
        for case in OFFICIAL_TEST_CASES:
            assert isinstance(case, EvaluationTestCase)
            assert case.test_id.startswith("TEST-")

    def test_to_evaluation_input_for_all(self) -> None:
        for case in OFFICIAL_TEST_CASES:
            evaluation_input = case.to_evaluation_input("v1")
            assert evaluation_input.call_id == case.test_id
            assert evaluation_input.scenario == case.scenario


class TestTestCaseSchema:
    def test_invalid_id_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestCase(
                test_id="TEST-9999",
                name="x",
                category="SUCCESS",
                user_input="i",
                expected_behavior="b",
                expected_result="r",
                actual_response="a",
                scenario="s",
            )

    def test_min_max_score_validation(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestCase(
                test_id="TEST-001",
                name="x",
                category="SUCCESS",
                user_input="i",
                expected_behavior="b",
                expected_result="r",
                actual_response="a",
                scenario="s",
                min_score=90,
                max_score=50,
            )

    def test_min_max_confidence_validation(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestCase(
                test_id="TEST-001",
                name="x",
                category="SUCCESS",
                user_input="i",
                expected_behavior="b",
                expected_result="r",
                actual_response="a",
                scenario="s",
                min_confidence=0.9,
                max_confidence=0.5,
            )


class TestScenarioContent:
    def test_success_case_expects_no_failure(self) -> None:
        case = OFFICIAL_TEST_CASES_BY_ID["TEST-001"]
        assert case.expected_failure_type == FailureType.NONE
        assert case.expected_failure_detected is False

    def test_incorrect_answer_expectation(self) -> None:
        case = OFFICIAL_TEST_CASES_BY_ID["TEST-002"]
        assert case.expected_failure_type == FailureType.INCORRECT_ANSWER

    def test_context_loss_has_context(self) -> None:
        case = OFFICIAL_TEST_CASES_BY_ID["TEST-003"]
        assert case.conversation_context, "context-loss test must carry prior context"

    def test_multi_failure_has_context(self) -> None:
        case = OFFICIAL_TEST_CASES_BY_ID["TEST-020"]
        assert case.conversation_context
        assert case.expected_failure_type == FailureType.CONTEXT_LOSS
