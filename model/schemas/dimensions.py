"""Evaluation dimension definitions and default weights.

All scoring components import these constants so dimension names and
default weights stay consistent across judge, scoring engine, confidence
engine, failure detector and regression evaluator.
"""

from __future__ import annotations

#: The five dimensions the Independent Judge scores on.
DIMENSIONS: tuple[str, ...] = (
    "correctness",
    "context_handling",
    "recovery",
    "policy_compliance",
    "conversation_quality",
)

#: Default configurable weights used by the deterministic scoring engine.
DEFAULT_WEIGHTS: dict[str, float] = {
    "correctness": 0.30,
    "context_handling": 0.20,
    "recovery": 0.20,
    "policy_compliance": 0.15,
    "conversation_quality": 0.15,
}

#: Default overall pass threshold (0-100 scale) for the scoring engine.
DEFAULT_PASS_THRESHOLD: float = 70.0

#: Default confidence threshold (0-1 scale) below which a human review is required.
DEFAULT_CONFIDENCE_THRESHOLD: float = 0.70
