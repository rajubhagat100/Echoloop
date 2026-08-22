"""Tests for the structured-output parser (malformed output handling)."""

from __future__ import annotations

import json

import pytest

from model.judge import (
    JudgeEmptyResponseError,
    JudgeOutputError,
    JudgeValidationError,
    extract_json_object,
    parse_judge_result,
)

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


class TestExtractJsonObject:
    def test_plain_json(self) -> None:
        assert extract_json_object(json.dumps(VALID)) == VALID

    def test_json_with_surrounding_prose(self) -> None:
        raw = "Here is my evaluation:\n" + json.dumps(VALID) + "\nHope that helps."
        assert extract_json_object(raw) == VALID

    def test_fenced_json(self) -> None:
        raw = "```json\n" + json.dumps(VALID) + "\n```"
        assert extract_json_object(raw) == VALID

    def test_fenced_no_lang(self) -> None:
        raw = "```\n" + json.dumps(VALID) + "\n```"
        assert extract_json_object(raw) == VALID

    def test_non_dict_json_returns_none(self) -> None:
        assert extract_json_object("[1, 2, 3]") is None

    def test_empty_returns_none(self) -> None:
        assert extract_json_object("") is None
        assert extract_json_object("   ") is None
        assert extract_json_object("no json here") is None

    def test_unbalanced_braces_returns_none(self) -> None:
        assert extract_json_object('{"correctness": 82') is None


class TestParseJudgeResult:
    def test_valid_json(self) -> None:
        result = parse_judge_result(json.dumps(VALID))
        assert result.correctness == 82.0
        assert result.confidence == 0.72

    def test_fenced_output(self) -> None:
        raw = "Sure, evaluating now:\n```json\n" + json.dumps(VALID) + "\n```"
        assert parse_judge_result(raw).correctness == 82.0

    def test_empty_response(self) -> None:
        with pytest.raises(JudgeEmptyResponseError):
            parse_judge_result("")
        with pytest.raises(JudgeEmptyResponseError):
            parse_judge_result("   \n  ")

    def test_not_json(self) -> None:
        with pytest.raises(JudgeOutputError):
            parse_judge_result("This is not JSON at all.")

    def test_missing_field(self) -> None:
        data = dict(VALID)
        del data["confidence"]
        with pytest.raises(JudgeValidationError):
            parse_judge_result(json.dumps(data))

    def test_invalid_score_range(self) -> None:
        data = dict(VALID)
        data["correctness"] = 150
        with pytest.raises(JudgeValidationError):
            parse_judge_result(json.dumps(data))

    def test_invalid_confidence_range(self) -> None:
        data = dict(VALID)
        data["confidence"] = 5
        with pytest.raises(JudgeValidationError):
            parse_judge_result(json.dumps(data))

    def test_reasoning_not_dict(self) -> None:
        data = dict(VALID)
        data["reasoning"] = "flat reasoning"
        with pytest.raises(JudgeValidationError):
            parse_judge_result(json.dumps(data))

    def test_numeric_string_score_coerced(self) -> None:
        data = dict(VALID)
        data["correctness"] = "82"
        result = parse_judge_result(json.dumps(data))
        assert result.correctness == 82.0

    def test_non_numeric_string_score_rejected(self) -> None:
        data = dict(VALID)
        data["correctness"] = "high"
        with pytest.raises(JudgeValidationError):
            parse_judge_result(json.dumps(data))

    def test_error_message_contains_location(self) -> None:
        data = dict(VALID)
        data["correctness"] = 150
        with pytest.raises(JudgeValidationError, match="correctness"):
            parse_judge_result(json.dumps(data))
