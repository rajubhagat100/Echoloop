"""Independent Judge (Module 2).

Public surface: the ``JudgeModel`` interface, the LLM-backed judge, the
deterministic mock judge, the prompt builder, the structured-output parser
and explicit error types.
"""

from __future__ import annotations

from .base import JudgeModel
from .errors import (
    JudgeEmptyResponseError,
    JudgeError,
    JudgeOutputError,
    JudgeProviderError,
    JudgeTimeoutError,
    JudgeValidationError,
)
from .llm_judge import LLMJudge
from .mock_judge import MOCK_SCENARIOS, MockJudge, infer_mock_scenario
from .parser import extract_json_object, parse_judge_result
from .prompts import SYSTEM_PROMPT, JUDGE_PROMPT_TEMPLATE, build_judge_messages
from .provider import ChatMessage, LLMProvider

__all__ = [
    "ChatMessage",
    "JUDGE_PROMPT_TEMPLATE",
    "LLMJudge",
    "LLMProvider",
    "MOCK_SCENARIOS",
    "MockJudge",
    "JudgeEmptyResponseError",
    "JudgeError",
    "JudgeModel",
    "JudgeOutputError",
    "JudgeProviderError",
    "JudgeTimeoutError",
    "JudgeValidationError",
    "SYSTEM_PROMPT",
    "build_judge_messages",
    "extract_json_object",
    "infer_mock_scenario",
    "parse_judge_result",
]
