"""Deterministic context-completeness estimation.

Measures whether enough information was available to evaluate the response
reliably. It accepts a mapping of field name -> value (e.g. a dumped
EvaluationInput) so partial inputs can be analyzed.

Logic (all deterministic, no LLM):

1. Critical fields contribute weight when present:
     user_input         0.30
     expected_behavior  0.25
     expected_result    0.15
     actual_response    0.30
   (a value is "present" when it is not None and, for strings, non-empty)

2. A missing critical field additionally applies a severe penalty
   multiplier, because evaluating without it is unreliable:
     missing user_input          -> * 0.50
     missing expected_behavior   -> * 0.60
     missing expected_result     -> * 0.70
     missing actual_response     -> * 0.30   (evaluation becomes meaningless)

3. Optional fields add a small bonus when present but never punish absence:
     conversation_context +0.05, scenario +0.03, root_cause +0.02, digital_twin +0.02

Result is clipped to [0, 1]. With a schema-valid EvaluationInput all critical
fields are always present, so completeness is 1.0 (this is by design: the
schema makes these fields mandatory).
"""

from __future__ import annotations

from collections.abc import Mapping

_CRITICAL_WEIGHTS: dict[str, float] = {
    "user_input": 0.30,
    "expected_behavior": 0.25,
    "expected_result": 0.15,
    "actual_response": 0.30,
}

_MISSING_PENALTY: dict[str, float] = {
    "user_input": 0.50,
    "expected_behavior": 0.60,
    "expected_result": 0.70,
    "actual_response": 0.30,
}

_OPTIONAL_BONUS: dict[str, float] = {
    "conversation_context": 0.05,
    "scenario": 0.03,
    "root_cause": 0.02,
    "digital_twin": 0.02,
}


def _is_present(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict)):
        return len(value) > 0
    return True


def _clip(value: float) -> float:
    return max(0.0, min(1.0, value))


def calculate_context_completeness(context: Mapping[str, object]) -> float:
    """Return a 0.0-1.0 estimate of how complete the evaluation context is."""

    score = sum(weight for name, weight in _CRITICAL_WEIGHTS.items() if _is_present(context.get(name)))

    for name, penalty in _MISSING_PENALTY.items():
        if not _is_present(context.get(name)):
            score *= penalty

    bonus = sum(value for name, value in _OPTIONAL_BONUS.items() if _is_present(context.get(name)))

    return _clip(score + bonus)
