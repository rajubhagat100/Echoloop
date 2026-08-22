"""Tests for the EvaluationHarness (runner, error isolation, determinism)."""

from __future__ import annotations

import asyncio

import pytest

from model.harness import (
    EvaluationHarness,
    MockEvaluationPipeline,
    OFFICIAL_TEST_CASES,
)
from model.harness.pipeline import EvaluationOutcome
from model.schemas import (
    EvaluationTestCase,
    FailureType,
    ReviewDecisionType,
)
from model.tests.failure_fixtures import make_input

MOCK = MockEvaluationPipeline()


class RaisingPipeline:
    """Pipeline that fails for a specific call_id and passes for others."""

    def __init__(self, fail_call_id: str) -> None:
        self._fail_call_id = fail_call_id
        self._inner = MockEvaluationPipeline()

    async def evaluate(self, evaluation_input) -> EvaluationOutcome:
        if evaluation_input.call_id == self._fail_call_id:
            raise RuntimeError("intentional pipeline failure")
        return await self._inner.evaluate(evaluation_input)


class TestRunTest:
    def test_success_case(self) -> None:
        case = OFFICIAL_TEST_CASES[0]
        result = asyncio.run(EvaluationHarness(MOCK).run_test(case, "v1"))
        assert result.passed is True
        assert result.error is None
        assert result.test_id == "TEST-001"
        assert result.score is not None
        assert result.mismatch_details == []

    def test_failing_expectation(self) -> None:
        case = OFFICIAL_TEST_CASES[0].model_copy(update={"expected_failure_type": "context_loss"})
        result = asyncio.run(EvaluationHarness(MOCK).run_test(case, "v1"))
        assert result.passed is False
        assert result.mismatch_details, "failing test must explain why"
        assert result.mismatch_details[0].field == "failure_type"

    def test_error_isolation(self) -> None:
        case = OFFICIAL_TEST_CASES[1]  # TEST-002
        pipeline = RaisingPipeline(fail_call_id="TEST-002")
        result = asyncio.run(EvaluationHarness(pipeline).run_test(case, "v1"))
        assert result.passed is False
        assert result.error is not None
        assert "intentional pipeline failure" in result.error
        assert result.mismatch_details[0].field == "execution"


class TestRunAll:
    def test_all_20_pass_with_mock(self) -> None:
        summary = asyncio.run(EvaluationHarness(MOCK).run_all("v1"))
        assert summary.total_tests == 20
        assert summary.passed_tests == 20
        assert summary.failed_tests == 0
        assert summary.execution_errors == 0

    def test_results_order_matches_scenarios(self) -> None:
        summary = asyncio.run(EvaluationHarness(MOCK).run_all("v1"))
        assert [r.test_id for r in summary.results] == [c.test_id for c in OFFICIAL_TEST_CASES]

    def test_failure_and_review_rates_computed(self) -> None:
        summary = asyncio.run(EvaluationHarness(MOCK).run_all("v1"))
        assert summary.failure_rate > 0.0  # the official suite contains failures
        assert summary.review_rate > 0.0
        assert summary.failure_distribution


class TestDeterminism:
    def _comparable(self, summary) -> dict:
        return summary.model_dump(
            mode="json",
            exclude={
                "run_id": True,
                "started_at": True,
                "completed_at": True,
                "results": {
                    "__all__": {
                        "execution_time_ms": True,
                        "evaluation": {
                            "created_at": True,
                            "evaluation_id": True,
                            "call_id": True,
                            "agent_version": True,
                            "dimension_scores": True,
                            "overall_score": True,
                            "status": True,
                            "confidence": True,
                            "failure_detected": True,
                            "failure_type": True,
                            "severity": True,
                            "human_review_required": True,
                            "human_review_reason": True,
                            "reasoning": True,
                            "recommendations": True,
                            "timestamp": True,
                            "input_metadata": True,
                            "judge_result": True,
                            "score_result": True,
                            "confidence_result": True,
                            "failure_result": True,
                            "review_decision": True,
                            "overall_status": True,
                            "started_at": True,
                            "completed_at": True,
                            "execution_time_ms": True,
                            "service_version": True,
                            "errors": True,
                            "metadata": True,
                        },
                    },
                },
            },
        )

    def test_two_runs_identical(self) -> None:
        harness = EvaluationHarness(MOCK)
        first = asyncio.run(harness.run_all("v1", run_id="run-a"))
        second = asyncio.run(harness.run_all("v1", run_id="run-b"))
        assert self._comparable(first) == self._comparable(second)

    def test_sequential_and_concurrent_identical(self) -> None:
        sequential = asyncio.run(EvaluationHarness(MOCK, concurrent=False).run_all("v1", run_id="seq"))
        concurrent = asyncio.run(EvaluationHarness(MOCK, concurrent=True).run_all("v1", run_id="con"))
        assert self._comparable(sequential) == self._comparable(concurrent)


class TestErrorIsolationInRun:
    def test_one_failing_test_does_not_stop_run(self) -> None:
        fail_case = OFFICIAL_TEST_CASES[6]  # TEST-007
        pipeline = RaisingPipeline(fail_call_id=fail_case.test_id)
        summary = asyncio.run(EvaluationHarness(pipeline).run_all("v1"))
        assert summary.execution_errors == 1
        assert summary.total_tests == 20
        # all other tests still produced results
        non_errors = [r for r in summary.results if r.error is None]
        assert len(non_errors) == 19
        # TEST-008 through TEST-020 still executed
        executed_ids = {r.test_id for r in summary.results if r.error is None}
        assert {"TEST-008", "TEST-015", "TEST-020"}.issubset(executed_ids)


class TestDisabledTests:
    def test_disabled_tests_skipped(self) -> None:
        scenarios = [
            case.model_copy(update={"enabled": False})
            if case.test_id == "TEST-001"
            else case
            for case in OFFICIAL_TEST_CASES
        ]
        harness = EvaluationHarness(MOCK, scenarios=scenarios)
        summary = asyncio.run(harness.run_all("v1"))
        assert summary.total_tests == 19
        assert "TEST-001" not in {r.test_id for r in summary.results}


class TestOfficialCount:
    def test_official_harness_contains_exactly_20_tests(self) -> None:
        assert len(OFFICIAL_TEST_CASES) == 20
        ids = [case.test_id for case in OFFICIAL_TEST_CASES]
        for i in range(1, 21):
            assert f"TEST-{i:03d}" in ids
        assert len(set(ids)) == 20
