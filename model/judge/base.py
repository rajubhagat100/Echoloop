"""JudgeModel interface.

The rest of the evaluation system only depends on this interface. Whether
the concrete judge is an LLM, a local model, a rule-based mock or something
else is an implementation detail. This keeps the pipeline provider-
independent and lets the full test suite run without any API key.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from model.schemas import EvaluationInput, JudgeResult


class JudgeModel(ABC):
    """Independent evaluator of a single agent response.

    Contract: given an ``EvaluationInput``, produce a structured
    ``JudgeResult`` with dimension-level scores, per-dimension auditable
    reasoning, evidence and a judge confidence. Implementations must be
    deterministic-friendly, safe to retry, and must NOT compute overall
    weighted scores, pass/fail or regression (those belong to later modules).
    """

    @abstractmethod
    async def evaluate(self, evaluation_input: EvaluationInput) -> JudgeResult:
        """Evaluate ``evaluation_input`` and return a structured verdict.

        Raises ``evaluation.judge.errors.JudgeError`` subclasses on
        provider failure or malformed output; never returns a silently
        fabricated pass.
        """
        raise NotImplementedError
