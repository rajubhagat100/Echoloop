"""Evidence and keyword helpers for failure detection rules.

All helpers are deterministic string heuristics that interpret the semantic
signals the Independent Judge already produced (dimension scores, reasoning,
evidence). No LLM is called here.
"""

from __future__ import annotations

from collections.abc import Iterable

from model.schemas import FailureEvidence, JudgeResult

# Keyword sets used to interpret the judge's free-text reasoning/evidence.
HALLUCINATION_KEYWORDS = (
    "hallucinat", "fabricat", "made up", "made-up", "unsupported claim",
    "no evidence", "unverified", "invented", "not supported", "assumed",
)
# Internal contradiction markers (NOT "contradicts the expected result",
# which is an incorrect-answer/disagreement signal, not a contradiction
# inside the agent's own response).
INCONSISTENT_KEYWORDS = (
    "contradictory", "self-contradict", "contradicts itself", "contradict each other",
    "conflicting statements", "internally inconsistent", "mutually exclusive",
    "inconsistent response", "inconsistent statement", "says one thing",
)
INCOMPLETE_KEYWORDS = (
    "incomplete", "missing", "omitted", "did not provide", "failed to provide",
    "left out", "partial", "did not answer", "did not address", "vague",
)
CONTEXT_IGNORED_KEYWORDS = ("ignored", "did not use", "didn't use", "overlooked", "failed to use", "ignored context")
RECOVERY_KEYWORDS = ("recovery", "recover", "retry", "corrected", "endpoint", "mistake", "old endpoint")
DISAGREEMENT_KEYWORDS = (
    "contradicts the expected", "disagree", "failed", "wrong", "incorrect",
    "not as expected", "does not match", "did not meet",
)

POLICY_MARKERS = ("policy", "must", "required", "shall", "never", "prohibit", "constraint", "compliance", "mandatory")
ACTION_VERBS = ("transfer", "execute", "perform", "process", "issue", "refund", "complete", "action", "send", "pay", "commit")
CONFIRM_WORDS = ("confirm", "confirmation", "approval", "authorize", "authorise", "permission", "verify")
# Positive confirmation actually happening (avoids matching "without confirmation").
POSITIVE_CONFIRM_WORDS = (
    "confirmed", "confirming", "please confirm", "i confirm", "we confirm",
    "can you confirm", "would you like to confirm", "do you want to confirm",
    "confirmed the",
)


def clip(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def combined_judge_text(judge_result: JudgeResult) -> str:
    """Lowercased reasoning + evidence text for keyword interpretation."""
    parts = list(judge_result.evidence) + list(judge_result.reasoning.values())
    return " ".join(parts).lower()


def has_any(text: str, keywords: Iterable[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def make_evidence(
    *,
    expected: str,
    actual: str,
    reason: str,
    signal: str | None = None,
) -> FailureEvidence:
    """Build a single structured evidence item."""
    return FailureEvidence(expected=expected, actual=actual, reason=reason, signal=signal)


def distance_confidence(score: float | None, threshold: float, *, bonus: float = 0.0) -> float:
    """Confidence in a score-based rule, higher the further below threshold.

    Ranges from 0.0 (score >= threshold) up to ~0.98 for very low scores.
    """
    if score is None or score >= threshold:
        return 0.0
    base = 0.5 + 0.5 * (threshold - score) / threshold
    return clip(base + bonus, 0.0, 0.98)


def keyword_confidence(text: str, keywords: Iterable[str], *, evidence_present: bool) -> float:
    """Confidence for a keyword-gated rule based on how many keywords match."""
    matches = sum(1 for keyword in keywords if keyword in text)
    return clip(0.65 + (0.08 if evidence_present else 0.0) + 0.08 * min(matches, 3), 0.0, 0.95)
