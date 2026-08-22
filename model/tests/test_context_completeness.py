"""Tests for the deterministic context-completeness calculator."""

from __future__ import annotations

import pytest

from model.confidence import calculate_context_completeness


def complete_context(**overrides: object) -> dict[str, object]:
    context: dict[str, object] = {
        "call_id": "CALL-1",
        "agent_version": "v1",
        "user_input": "My bill is wrong.",
        "expected_behavior": "Verify and correct the bill.",
        "expected_result": "Bill corrected to $120.",
        "actual_response": "I corrected your bill to $120.",
        "conversation_context": [],
        "scenario": "billing",
        "root_cause": "double-charge",
        "digital_twin": "replay-1",
    }
    context.update(overrides)
    return context


class TestContextCompleteness:
    def test_complete_input(self) -> None:
        assert calculate_context_completeness(complete_context()) == 1.0

    def test_missing_expected_behavior_lowers_confidence(self) -> None:
        complete = calculate_context_completeness(complete_context())
        missing = calculate_context_completeness(complete_context(expected_behavior=""))
        assert missing < complete
        assert missing < 0.6

    def test_missing_actual_response_very_low(self) -> None:
        missing = calculate_context_completeness(complete_context(actual_response=None))
        assert missing < 0.4

    def test_missing_user_input_lowers(self) -> None:
        missing = calculate_context_completeness(complete_context(user_input=""))
        assert missing < 0.7

    def test_missing_expected_result_lowers(self) -> None:
        complete = calculate_context_completeness(complete_context())
        missing = calculate_context_completeness(complete_context(expected_result=None))
        assert missing < complete

    def test_optional_fields_do_not_punish(self) -> None:
        minimal = complete_context(
            conversation_context=None,
            scenario=None,
            root_cause=None,
            digital_twin=None,
        )
        assert calculate_context_completeness(minimal) == 1.0

    def test_optional_fields_never_exceed_one(self) -> None:
        full = complete_context(conversation_context=[{"role": "user", "content": "hi"}])
        assert calculate_context_completeness(full) <= 1.0

    def test_empty_string_treated_as_missing(self) -> None:
        assert calculate_context_completeness(complete_context(actual_response=" ")) < 1.0

    def test_returns_between_zero_and_one(self) -> None:
        for context in [
            {},
            {"user_input": "hi"},
            complete_context(),
            complete_context(actual_response=None, expected_behavior=None),
        ]:
            assert 0.0 <= calculate_context_completeness(context) <= 1.0
