"""Schema tests for the Module 2 JudgeResult structured output."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.schemas import EvaluationInput, JudgeInput, JudgeResult

REASONING = {
    "correctness": "Matches expected result.",
    "context_handling": "Used prior context.",
    "recovery": "Recovered correctly.",
    "policy_compliance": "Compliant with policy.",
    "conversation_quality": "Clear and concise.",
}


def base(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "correctness": 82.0,
        "context_handling": 91.0,
        "recovery": 64.0,
        "policy_compliance": 95.0,
        "conversation_quality": 87.0,
        "reasoning": REASONING,
        "evidence": ["Agent confirmed the refund of $49.99."],
        "confidence": 0.72,
    }
    data.update(overrides)
    return data


class TestJudgeResultSchema:
    def test_valid_full_result(self) -> None:
        result = JudgeResult(**base())
        assert result.correctness == 82.0
        assert result.recovery == 64.0
        assert result.recovery_applicable is True
        assert result.evidence == ["Agent confirmed the refund of $49.99."]

    def test_evidence_defaults_to_empty(self) -> None:
        result = JudgeResult(**{k: v for k, v in base().items() if k != "evidence"})
        assert result.evidence == []

    @pytest.mark.parametrize("dim", ["correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality"])
    def test_score_out_of_range_rejected(self, dim: str) -> None:
        for bad in (-1, 101):
            with pytest.raises(ValidationError):
                JudgeResult(**base(**{dim: bad}))

    def test_confidence_out_of_range_rejected(self) -> None:
        for bad in (-0.1, 1.1):
            with pytest.raises(ValidationError):
                JudgeResult(**base(confidence=bad))

    def test_recovery_null_with_applicable_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**base(recovery=None, recovery_applicable=True))

    def test_recovery_value_when_not_applicable_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**base(recovery=64.0, recovery_applicable=False))

    def test_recovery_not_applicable_valid(self) -> None:
        result = JudgeResult(**base(recovery=None, recovery_applicable=False))
        assert result.recovery is None
        assert result.recovery_applicable is False
        assert result.to_dimension_scores()["recovery"] is None

    def test_reasoning_missing_key_rejected(self) -> None:
        reasoning = dict(REASONING)
        del reasoning["policy_compliance"]
        with pytest.raises(ValidationError):
            JudgeResult(**base(reasoning=reasoning))

    def test_reasoning_extra_key_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**base(reasoning={**REASONING, "bonus": "extra"}))

    def test_reasoning_empty_string_rejected(self) -> None:
        reasoning = dict(REASONING)
        reasoning["correctness"] = ""
        with pytest.raises(ValidationError):
            JudgeResult(**base(reasoning=reasoning))

    def test_score_types_coerced_from_int(self) -> None:
        result = JudgeResult(**{**base(), "correctness": 82})
        assert isinstance(result.correctness, float)


class TestJudgeInputSchema:
    def test_valid_input(self) -> None:
        judge_input = JudgeInput(
            evaluation_id="E-1",
            call_id="C-1",
            user_input="hi",
            expected_behavior="greet",
            expected_result="hello",
            actual_response="hello",
        )
        assert judge_input.conversation_context == []

    def test_optional_fields_default(self) -> None:
        judge_input = JudgeInput(
            evaluation_id="E-1",
            call_id="C-1",
            user_input="hi",
            expected_behavior="greet",
            expected_result="hello",
            actual_response="hello",
            scenario="test",
        )
        assert judge_input.scenario == "test"
        assert judge_input.root_cause is None


class TestEvaluationInputForJudge:
    def test_can_build_from_sample(self) -> None:
        inp = EvaluationInput(
            call_id="CALL-0001",
            agent_version="v1",
            user_input="What did I ask you earlier?",
            expected_behavior="Recall the previous request.",
            expected_result="Agent recalls the Python sorting algorithm request.",
            actual_response="You asked about a Python sorting algorithm.",
        )
        assert inp.expected_behavior == "Recall the previous request."
