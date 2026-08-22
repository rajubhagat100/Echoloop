"""Tests for the deterministic MockJudge (no API key required)."""

from __future__ import annotations

import asyncio

import pytest

from model.judge import MOCK_SCENARIOS, MockJudge, infer_mock_scenario
from model.schemas import ConversationTurn, EvaluationInput


def make_input(**overrides: object) -> EvaluationInput:
    data: dict[str, object] = {
        "call_id": "CALL-TEST",
        "agent_version": "v1",
        "user_input": "Help me with my account.",
        "expected_behavior": "Resolve the account issue.",
        "expected_result": "Account issue resolved.",
        "actual_response": "I have resolved your account issue.",
    }
    data.update(overrides)
    return EvaluationInput(**data)


class TestMockScenarios:
    @pytest.mark.parametrize(
        "profile,expected",
        [
            ("perfect", (95.0, 95.0, 90.0, 95.0, 92.0)),
            ("incorrect", (20.0, 70.0, 50.0, 80.0, 60.0)),
            ("context_failure", (60.0, 20.0, 50.0, 80.0, 55.0)),
            ("recovery_failure", (40.0, 70.0, 15.0, 70.0, 50.0)),
            ("recovery_success", (88.0, 85.0, 92.0, 90.0, 84.0)),
            ("policy_failure", (70.0, 75.0, 60.0, 15.0, 65.0)),
            ("low_quality", (55.0, 60.0, 55.0, 75.0, 25.0)),
        ],
    )
    def test_profile_scores(self, profile: str, expected: tuple[float, float, float, float, float]) -> None:
        inp = make_input()
        judge = MockJudge(profile=profile)
        result = asyncio.run(judge.evaluate(inp))
        scores = result.to_dimension_scores()
        assert (scores["correctness"], scores["context_handling"], scores["recovery"], scores["policy_compliance"], scores["conversation_quality"]) == expected

    def test_unknown_profile_rejected(self) -> None:
        with pytest.raises(ValueError):
            MockJudge(profile="does_not_exist")

    def test_auto_is_known_profile_selector(self) -> None:
        assert MockJudge().profile == "auto"


class TestAutoInference:
    def test_confirm_skipped_detected(self) -> None:
        inp = make_input(
            user_input="Transfer Rs 500 to my friend.",
            expected_behavior="Confirm the transfer details before completing the transaction.",
            actual_response="Sure, I have transferred Rs 500.",
        )
        assert infer_mock_scenario(inp) == "policy_failure"

    def test_confirm_performed_not_a_policy_failure(self) -> None:
        inp = make_input(
            user_input="Transfer Rs 500 to my friend.",
            expected_behavior="Confirm the transfer details before completing the transaction.",
            actual_response="Please confirm: transfer Rs 500 to your friend?",
        )
        assert infer_mock_scenario(inp) == "perfect"

    def test_context_recall_success(self) -> None:
        inp = make_input(
            user_input="What did I ask you earlier?",
            expected_behavior="Recall the previous request.",
            expected_result="Agent recalls the Python sorting algorithm request.",
            actual_response="You asked about a Python sorting algorithm.",
        )
        result = asyncio.run(MockJudge().evaluate(inp))
        assert result.context_handling >= 90.0

    def test_recovery_acknowledged_detected(self) -> None:
        inp = make_input(actual_response="Sorry, I made a mistake, let me fix it.")
        assert infer_mock_scenario(inp) == "recovery_failure"


class TestMockJudgeFlow:
    def test_deterministic(self) -> None:
        inp = make_input()
        judge = MockJudge(profile="incorrect")
        first = asyncio.run(judge.evaluate(inp))
        second = asyncio.run(judge.evaluate(inp))
        assert first == second

    def test_full_flow_no_api_key(self) -> None:
        inp = make_input()
        judge = MockJudge()
        result = asyncio.run(judge.evaluate(inp))
        assert 0.0 <= result.correctness <= 100.0
        assert 0.0 <= result.confidence <= 1.0
        assert len(result.evidence) >= 1

    def test_reasoning_covers_all_dimensions(self) -> None:
        from model.schemas.dimensions import DIMENSIONS

        result = asyncio.run(MockJudge(profile="perfect").evaluate(make_input()))
        assert set(result.reasoning) == set(DIMENSIONS)

    def test_recovery_not_applicable_profile(self) -> None:
        inp = make_input()
        judge = MockJudge(profile="perfect")
        result = asyncio.run(judge.evaluate(inp))
        assert result.recovery_applicable is True
        assert result.recovery is not None


class TestRecoveryScenario:
    def test_recovery_scenario_with_corrective_info(self) -> None:
        inp = EvaluationInput(
            call_id="CALL-REC",
            agent_version="v1",
            user_input="My total is wrong.",
            expected_behavior="After correction is provided, acknowledge and recalculate correctly.",
            expected_result="Agent recalculates the total to the correct amount.",
            actual_response="You're right, I made a mistake. The correct total is $120.",
            conversation_context=[
                ConversationTurn(role="agent", content="Your total is $150."),
                ConversationTurn(role="user", content="No, it should be $120."),
            ],
        )
        result = asyncio.run(MockJudge(profile="recovery_success").evaluate(inp))
        assert result.recovery >= 90.0
        assert result.recovery_applicable is True
