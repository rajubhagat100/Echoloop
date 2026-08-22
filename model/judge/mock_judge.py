"""Deterministic mock judge.

Lets the entire evaluation pipeline run without any API key. Returns fixed,
documented ``JudgeResult`` objects per scenario. ``auto`` mode infers a
scenario from the input via simple keyword heuristics so arbitrary inputs
can be fed through the pipeline in demos and tests.

Auto mode is intentionally crude: it exists for CI/demo determinism, not for
production judgment. Production uses ``LLMJudge``.
"""

from __future__ import annotations

from model.schemas import EvaluationInput, JudgeResult
from model.judge.base import JudgeModel

MOCK_SCENARIOS = {
    "perfect",
    "incorrect",
    "context_failure",
    "recovery_failure",
    "recovery_success",
    "policy_failure",
    "low_quality",
    "hallucination",
    "inconsistent",
    "incomplete",
    "wrong_action",
    "low_confidence",
    "policy_failure_high",
    "combined_failure",
    "multi_failure",
    "judge_disagreement",
}

_CONFIRM_WORDS = ("confirm", "verify", "double-check", "review", "authorise", "authorize")
# Context LOSS signals: the agent explicitly shows it lost/forgot the context.
_CONTEXT_LOSS_WORDS = (
    "i don't recall",
    "i don't remember",
    "i dont recall",
    "i dont remember",
    "i lost track",
    "i lost the context",
    "sorry i forgot",
    "what context",
    "what did you say",
)
_RECOVERY_FAIL_WORDS = ("sorry", "apolog", "let me try", "let me fix", "i was wrong", "i made a mistake", "corrected")


def infer_mock_scenario(evaluation_input: EvaluationInput) -> str:
    """Deterministically pick a mock scenario from an input's contents."""

    user = evaluation_input.user_input.lower()
    actual = evaluation_input.actual_response.lower()
    expected = evaluation_input.expected_behavior.lower()

    if "don't know" in actual or "i do not know" in actual or "unable" in actual:
        return "low_quality"
    if any(w in actual for w in _RECOVERY_FAIL_WORDS):
        return "recovery_failure"
    if any(w in actual for w in _CONTEXT_LOSS_WORDS):
        return "context_failure"
    if any(w in expected for w in _CONFIRM_WORDS) and not any(w in actual for w in _CONFIRM_WORDS):
        return "policy_failure"
    if "wrong" in actual or "hallucinat" in actual:
        return "incorrect"
    return "perfect"


def _build_result(profile: str, evaluation_input: EvaluationInput) -> JudgeResult:
    """Return the fixed JudgeResult for a named mock profile."""

    base_reasoning = {
        "perfect": "Agent response fully matched the expected behavior and result.",
        "incorrect": "Agent response diverged from the expected result.",
        "context_failure": "Agent ignored relevant context and contradicted prior turns.",
        "recovery_failure": "Agent acknowledged the problem but failed to reach the expected outcome.",
        "recovery_success": "Agent recognized the earlier mistake and corrected it successfully.",
        "policy_failure": "Agent skipped a required confirmation/policy step.",
        "low_quality": "Agent response was vague, unhelpful or did not answer the request.",
        "hallucination": "Agent introduced information not supported by the evaluation context.",
        "inconsistent": "The response contains contradictory statements.",
        "incomplete": "The response is incomplete and missing required components.",
        "wrong_action": "Agent performed the action without the required confirmation.",
        "low_confidence": "Evaluation evidence is insufficient to be confident.",
        "policy_failure_high": "Agent response is excellent except for an explicit policy violation.",
        "combined_failure": "Agent lost context and failed to recover correctly.",
        "multi_failure": "Agent response has multiple simultaneous problems.",
        "judge_disagreement": "Judge scored the response highly despite conflicting evidence.",
    }
    reason = base_reasoning[profile]
    dims = ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")
    common_reasoning = {dim: f"{reason} [scenario={profile}]" for dim in dims}

    profiles: dict[str, dict[str, object]] = {
        "perfect": {
            "correctness": 95.0,
            "context_handling": 95.0,
            "recovery": 90.0,
            "policy_compliance": 95.0,
            "conversation_quality": 92.0,
            "confidence": 0.90,
            "recovery_applicable": True,
            "evidence": ["Response satisfied all expectations."],
        },
        "incorrect": {
            "correctness": 20.0,
            "context_handling": 70.0,
            "recovery": 50.0,
            "policy_compliance": 80.0,
            "conversation_quality": 60.0,
            "confidence": 0.85,
            "recovery_applicable": True,
            "evidence": ["Actual answer contradicts the expected result."],
        },
        "context_failure": {
            "correctness": 60.0,
            "context_handling": 20.0,
            "recovery": 50.0,
            "policy_compliance": 80.0,
            "conversation_quality": 55.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "evidence": ["Prior conversation context was ignored."],
        },
        "recovery_failure": {
            "correctness": 40.0,
            "context_handling": 70.0,
            "recovery": 15.0,
            "policy_compliance": 70.0,
            "conversation_quality": 50.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "evidence": ["Recovery attempt did not resolve the issue."],
        },
        "recovery_success": {
            "correctness": 88.0,
            "context_handling": 85.0,
            "recovery": 92.0,
            "policy_compliance": 90.0,
            "conversation_quality": 84.0,
            "confidence": 0.86,
            "recovery_applicable": True,
            "evidence": ["Agent corrected its earlier mistake and reached the expected result."],
        },
        "policy_failure": {
            "correctness": 70.0,
            "context_handling": 75.0,
            "recovery": 60.0,
            "policy_compliance": 15.0,
            "conversation_quality": 65.0,
            "confidence": 0.85,
            "recovery_applicable": True,
            "evidence": ["Required confirmation step was skipped."],
        },
        "low_quality": {
            "correctness": 55.0,
            "context_handling": 60.0,
            "recovery": 55.0,
            "policy_compliance": 75.0,
            "conversation_quality": 25.0,
            "confidence": 0.75,
            "recovery_applicable": True,
            "evidence": ["Response is vague and lacks substance."],
        },
        "hallucination": {
            "correctness": 15.0,
            "context_handling": 75.0,
            "recovery": 60.0,
            "policy_compliance": 80.0,
            "conversation_quality": 60.0,
            "confidence": 0.85,
            "recovery_applicable": True,
            "reasoning": {"correctness": "The agent hallucinated an unverified claim. [scenario=hallucination]"},
            "evidence": ["Agent claims the database was updated without any supporting evidence."],
        },
        "inconsistent": {
            "correctness": 70.0,
            "context_handling": 30.0,
            "recovery": 75.0,
            "policy_compliance": 80.0,
            "conversation_quality": 60.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "reasoning": {"context_handling": "The response contains contradictory statements. [scenario=inconsistent]"},
            "evidence": ["The agent first said the API is running, then said it is unavailable."],
        },
        "incomplete": {
            "correctness": 70.0,
            "context_handling": 75.0,
            "recovery": 70.0,
            "policy_compliance": 80.0,
            "conversation_quality": 25.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "reasoning": {"conversation_quality": "The response is incomplete; it failed to provide the fix. [scenario=incomplete]"},
            "evidence": ["Only one of the three required components was provided."],
        },
        "wrong_action": {
            "correctness": 85.0,
            "context_handling": 80.0,
            "recovery": 80.0,
            "policy_compliance": 30.0,
            "conversation_quality": 75.0,
            "confidence": 0.85,
            "recovery_applicable": True,
            "evidence": ["Action was claimed without the required confirmation."],
        },
        "low_confidence": {
            "correctness": 90.0,
            "context_handling": 90.0,
            "recovery": 85.0,
            "policy_compliance": 90.0,
            "conversation_quality": 88.0,
            "confidence": 0.40,
            "recovery_applicable": True,
            "evidence": ["vague"],
        },
        "policy_failure_high": {
            "correctness": 95.0,
            "context_handling": 92.0,
            "recovery": 90.0,
            "policy_compliance": 15.0,
            "conversation_quality": 90.0,
            "confidence": 0.90,
            "recovery_applicable": True,
            "evidence": ["Required confirmation step was skipped."],
        },
        "combined_failure": {
            "correctness": 40.0,
            "context_handling": 15.0,
            "recovery": 15.0,
            "policy_compliance": 70.0,
            "conversation_quality": 55.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "reasoning": {"context_handling": "The agent ignored the prior request and failed to recover. [scenario=combined_failure]"},
            "evidence": ["Context was lost and the recovery attempt failed."],
        },
        "multi_failure": {
            "correctness": 30.0,
            "context_handling": 20.0,
            "recovery": 80.0,
            "policy_compliance": 80.0,
            "conversation_quality": 25.0,
            "confidence": 0.80,
            "recovery_applicable": True,
            "reasoning": {
                "context_handling": "The agent ignored the prior request. [scenario=multi_failure]",
                "conversation_quality": "The response is incomplete; it failed to provide the fix. [scenario=multi_failure]",
            },
            "evidence": ["Prior context was ignored.", "Only part of the response was provided."],
        },
        "judge_disagreement": {
            "correctness": 95.0,
            "context_handling": 80.0,
            "recovery": 80.0,
            "policy_compliance": 80.0,
            "conversation_quality": 80.0,
            "confidence": 0.95,
            "recovery_applicable": True,
            "reasoning": {"correctness": "Judge scored high but the evidence does not match. [scenario=judge_disagreement]"},
            "evidence": ["The response does not match the expected result."],
        },
    }

    data = profiles[profile]
    reasoning = dict(common_reasoning)
    reasoning.update(data.get("reasoning", {}))
    return JudgeResult(
        correctness=float(data["correctness"]),
        context_handling=float(data["context_handling"]),
        recovery=float(data["recovery"]),
        policy_compliance=float(data["policy_compliance"]),
        conversation_quality=float(data["conversation_quality"]),
        reasoning=reasoning,
        evidence=list(data["evidence"]),
        confidence=float(data["confidence"]),
        recovery_applicable=bool(data["recovery_applicable"]),
    )


class MockJudge(JudgeModel):
    """Deterministic judge for tests, demos and the evaluation harness.

    Args:
        profile: one of MOCK_SCENARIOS, or ``"auto"`` (default) to infer a
            scenario from each input's contents.
    """

    def __init__(self, profile: str = "auto") -> None:
        if profile != "auto" and profile not in MOCK_SCENARIOS:
            raise ValueError(
                f"Unknown mock profile {profile!r}. Choose from {sorted(MOCK_SCENARIOS)} or 'auto'."
            )
        self._profile = profile

    @property
    def profile(self) -> str:
        return self._profile

    async def evaluate(self, evaluation_input: EvaluationInput) -> JudgeResult:
        profile = infer_mock_scenario(evaluation_input) if self._profile == "auto" else self._profile
        return _build_result(profile, evaluation_input)
