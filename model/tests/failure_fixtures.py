"""Shared builders for failure-detection tests."""

from __future__ import annotations

from model.confidence import ConfidenceEngine
from model.schemas import (
    ConfidenceResult,
    ConversationTurn,
    EvaluationInput,
    JudgeResult,
    ScoreResult,
)
from model.schemas.dimensions import DIMENSIONS
from model.scoring import ScoringEngine


def full_scores(scores: dict[str, float]) -> dict[str, float]:
    return {name: scores.get(name, 80.0) for name in DIMENSIONS}


def make_input(**overrides: object) -> EvaluationInput:
    data: dict[str, object] = {
        "call_id": "CALL-F",
        "agent_version": "v1",
        "user_input": "Sort the list.",
        "expected_behavior": "Return the sorted list.",
        "expected_result": "[1,2,3]",
        "actual_response": "Here is [1,2,3].",
        "scenario": "coding",
    }
    data.update(overrides)
    return EvaluationInput(**data)


def make_judge(
    scores: dict[str, float],
    *,
    reasoning: dict[str, str] | None = None,
    evidence: list[str] | None = None,
    confidence: float = 0.9,
    recovery_applicable: bool = True,
) -> JudgeResult:
    scores = full_scores(scores)
    recovery = scores["recovery"] if recovery_applicable else None
    return JudgeResult(
        correctness=scores["correctness"],
        context_handling=scores["context_handling"],
        recovery=recovery,
        policy_compliance=scores["policy_compliance"],
        conversation_quality=scores["conversation_quality"],
        reasoning=reasoning or {dim: "ok" for dim in DIMENSIONS},
        evidence=evidence or [],
        confidence=confidence,
        recovery_applicable=recovery_applicable,
    )


def make_score(judge: JudgeResult) -> ScoreResult:
    return ScoringEngine().calculate(judge)


def make_confidence(
    confidence: float = 0.9,
    *,
    threshold: float = 0.70,
) -> ConfidenceResult:
    return ConfidenceResult(
        confidence=confidence,
        confidence_score=int(round(confidence * 100)),
        level="very_high" if confidence >= 0.9 else ("high" if confidence >= 0.75 else "medium"),
        threshold=threshold,
        above_threshold=confidence >= threshold,
        human_review_required=confidence < threshold,
        factors={
            "judge_confidence": confidence,
            "evidence_quality": 0.9,
            "score_consistency": 0.9,
            "context_completeness": 1.0,
        },
    )


def conversation_turn(content: str, role: str = "user") -> ConversationTurn:
    return ConversationTurn(role=role, content=content)


def pipeline(
    eval_input: EvaluationInput,
    scores: dict[str, float],
    *,
    reasoning: dict[str, str] | None = None,
    evidence: list[str] | None = None,
    judge_confidence: float = 0.9,
    eval_confidence: float = 0.9,
    recovery_applicable: bool = True,
) -> tuple[EvaluationInput, JudgeResult, ScoreResult, ConfidenceResult]:
    """Build all four inputs for the detector in one call."""
    judge = make_judge(
        scores,
        reasoning=reasoning,
        evidence=evidence,
        confidence=judge_confidence,
        recovery_applicable=recovery_applicable,
    )
    score = make_score(judge)
    confidence = ConfidenceEngine().calculate(eval_input, judge, score) if eval_confidence is None else make_confidence(eval_confidence)
    return eval_input, judge, score, confidence
