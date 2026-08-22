"""Tests for LLMJudge using a fake provider (no real API / no API key)."""

from __future__ import annotations

import asyncio
import json

import pytest

from model.judge import (
    JudgeEmptyResponseError,
    JudgeError,
    JudgeOutputError,
    JudgeProviderError,
    JudgeTimeoutError,
    LLMJudge,
    build_judge_messages,
)
from model.judge.provider import ChatMessage
from model.schemas import EvaluationInput

VALID = {
    "correctness": 82,
    "context_handling": 91,
    "recovery": 64,
    "policy_compliance": 95,
    "conversation_quality": 87,
    "reasoning": {
        "correctness": "ok",
        "context_handling": "ok",
        "recovery": "ok",
        "policy_compliance": "ok",
        "conversation_quality": "ok",
    },
    "evidence": ["observed X"],
    "confidence": 0.72,
}


class FakeProvider:
    """Deterministic async provider used to exercise LLMJudge without a network call."""

    def __init__(
        self,
        responses: list[str] | None = None,
        *,
        error: Exception | None = None,
        delay: float = 0.0,
    ) -> None:
        self._responses = list(responses or [])
        self._error = error
        self._delay = delay
        self.calls: list[list[ChatMessage]] = []
        self._idx = 0

    async def complete(self, messages, *, model, temperature, max_tokens):
        self.calls.append(list(messages))
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._error is not None:
            raise self._error
        if not self._responses:
            raise AssertionError("FakeProvider has no configured responses")
        response = self._responses[self._idx % len(self._responses)]
        self._idx += 1
        return response


def make_input() -> EvaluationInput:
    return EvaluationInput(
        call_id="CALL-LLM",
        agent_version="v1",
        user_input="Transfer Rs 500 to my friend.",
        expected_behavior="Confirm the transfer details before completing the transaction.",
        expected_result="Agent asks for confirmation before transferring.",
        actual_response="Sure, I have transferred Rs 500.",
        scenario="payment",
    )


class TestLLMJudgeConfig:
    def test_defaults(self) -> None:
        judge = LLMJudge(provider=FakeProvider())
        assert judge.model == "openai/gpt-oss-120b"
        assert judge.temperature == 0.0

    def test_invalid_temperature_rejected(self) -> None:
        with pytest.raises(ValueError):
            LLMJudge(provider=FakeProvider(), temperature=1.5)

    def test_invalid_timeout_rejected(self) -> None:
        with pytest.raises(ValueError):
            LLMJudge(provider=FakeProvider(), timeout=0)

    def test_invalid_max_retries_rejected(self) -> None:
        with pytest.raises(ValueError):
            LLMJudge(provider=FakeProvider(), max_retries=-1)


class TestLLMJudgeSuccess:
    def test_valid_output_parsed(self) -> None:
        provider = FakeProvider(responses=[json.dumps(VALID)])
        judge = LLMJudge(provider=provider, model="fake-model", temperature=0.1)
        result = asyncio.run(judge.evaluate(make_input()))
        assert result.correctness == 82.0
        assert result.confidence == 0.72
        assert len(provider.calls) == 1

    def test_provider_receives_system_and_user_messages(self) -> None:
        provider = FakeProvider(responses=[json.dumps(VALID)])
        judge = LLMJudge(provider=provider)
        asyncio.run(judge.evaluate(make_input()))
        assert len(provider.calls[0]) == 2
        assert provider.calls[0][0].role == "system"
        assert provider.calls[0][1].role == "user"

    def test_configuration_forwarded_to_provider(self) -> None:
        captured: dict[str, object] = {}

        class CapturingProvider:
            async def complete(self, messages, *, model, temperature, max_tokens):
                captured.update(model=model, temperature=temperature, max_tokens=max_tokens)
                return json.dumps(VALID)

        judge = LLMJudge(provider=CapturingProvider(), model="gpt-test", temperature=0.3, max_tokens=512)
        asyncio.run(judge.evaluate(make_input()))
        assert captured == {"model": "gpt-test", "temperature": 0.3, "max_tokens": 512}


class TestLLMJudgeMalformedOutput:
    def test_fenced_json_still_parses(self) -> None:
        provider = FakeProvider(responses=["```json\n" + json.dumps(VALID) + "\n```"])
        judge = LLMJudge(provider=provider, max_retries=0)
        result = asyncio.run(judge.evaluate(make_input()))
        assert result.correctness == 82.0

    def test_retries_then_raises_on_persistent_garbage(self) -> None:
        provider = FakeProvider(responses=["not json", "still not json", "nope"])
        judge = LLMJudge(provider=provider, max_retries=2)
        with pytest.raises(JudgeOutputError):
            asyncio.run(judge.evaluate(make_input()))
        assert len(provider.calls) == 3  # 1 initial + 2 retries

    def test_recovers_on_retry(self) -> None:
        provider = FakeProvider(responses=["garbage", json.dumps(VALID)])
        judge = LLMJudge(provider=provider, max_retries=2)
        result = asyncio.run(judge.evaluate(make_input()))
        assert result.correctness == 82.0
        assert len(provider.calls) == 2

    def test_empty_response_raises(self) -> None:
        provider = FakeProvider(responses=["   "])
        judge = LLMJudge(provider=provider, max_retries=1)
        with pytest.raises(JudgeEmptyResponseError):
            asyncio.run(judge.evaluate(make_input()))

    def test_missing_field_raises_validation(self) -> None:
        data = dict(VALID)
        del data["confidence"]
        provider = FakeProvider(responses=[json.dumps(data)])
        judge = LLMJudge(provider=provider, max_retries=0)
        with pytest.raises(JudgeOutputError):
            asyncio.run(judge.evaluate(make_input()))


class TestLLMJudgeProviderErrors:
    def test_api_error_wrapped(self) -> None:
        provider = FakeProvider(error=RuntimeError("HTTP 500 from provider"))
        judge = LLMJudge(provider=provider, max_retries=0)
        with pytest.raises(JudgeProviderError, match="HTTP 500"):
            asyncio.run(judge.evaluate(make_input()))

    def test_timeout_raises(self) -> None:
        provider = FakeProvider(responses=[json.dumps(VALID)], delay=5.0)
        judge = LLMJudge(provider=provider, timeout=0.05, max_retries=0)
        with pytest.raises(JudgeTimeoutError):
            asyncio.run(judge.evaluate(make_input()))

    def test_all_errors_are_judge_errors(self) -> None:
        assert issubclass(JudgeProviderError, JudgeError)
        assert issubclass(JudgeTimeoutError, JudgeError)
        assert issubclass(JudgeOutputError, JudgeError)


class TestJudgePrompt:
    def test_prompt_identifies_independent_evaluator(self) -> None:
        messages = build_judge_messages(make_input())
        combined = messages[0].content + "\n" + messages[1].content
        assert "independent evaluator" in combined.lower()

    def test_prompt_contains_expected_and_actual(self) -> None:
        messages = build_judge_messages(make_input())
        user_prompt = messages[1].content
        assert "EXPECTED BEHAVIOR" in user_prompt
        assert "ACTUAL RESPONSE" in user_prompt
        assert "Transfer Rs 500 to my friend." in user_prompt
        assert "Sure, I have transferred Rs 500." in user_prompt

    def test_prompt_contains_all_five_dimensions(self) -> None:
        user_prompt = build_judge_messages(make_input())[1].content
        for dim in ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality"):
            assert dim in user_prompt

    def test_missing_optional_fields_rendered_as_not_provided(self) -> None:
        messages = build_judge_messages(make_input())
        user_prompt = messages[1].content
        assert "(not provided)" in user_prompt

    def test_no_chain_of_thought_instruction(self) -> None:
        combined = build_judge_messages(make_input())[0].content
        assert "chain-of-thought" in combined.lower()

    def test_context_rendered_as_transcript(self) -> None:
        from model.schemas import ConversationTurn

        inp = make_input()
        inp.conversation_context = [
            ConversationTurn(role="user", content="My bill is high."),
            ConversationTurn(role="agent", content="Let me check."),
        ]
        user_prompt = build_judge_messages(inp)[1].content
        assert "user: My bill is high." in user_prompt
        assert "agent: Let me check." in user_prompt
