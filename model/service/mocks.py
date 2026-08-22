"""Deterministic service-level mocks for Module 9 tests and examples."""

from __future__ import annotations

from model.schemas import (
    ConfidenceLevel,
    ConfidenceResult,
    DimensionContribution,
    EvaluationInput,
    EvaluationStatus,
    FailureEvidence,
    FailureResult,
    FailureType,
    JudgeResult,
    PerformanceCategory,
    ReviewDecision,
    ReviewDecisionType,
    ReviewPriority,
    ScoreResult,
    Severity,
)
from model.schemas.dimensions import DEFAULT_WEIGHTS, DIMENSIONS


def make_judge_result(score: float = 85.0, confidence: float = 0.9) -> JudgeResult:
    return JudgeResult(
        correctness=score,
        context_handling=score,
        recovery=score,
        policy_compliance=score,
        conversation_quality=score,
        reasoning={dimension: "Deterministic service mock." for dimension in DIMENSIONS},
        evidence=["Deterministic evidence."],
        confidence=confidence,
    )


def make_score_result(score: float = 85.0, status: EvaluationStatus | None = None) -> ScoreResult:
    resolved_status = status or (EvaluationStatus.PASS if score >= 70 else EvaluationStatus.FAIL)
    dimensions = {dimension: score for dimension in DIMENSIONS}
    weighted = {dimension: round(score * weight, 2) for dimension, weight in DEFAULT_WEIGHTS.items()}
    return ScoreResult(
        dimension_scores=dimensions,
        weighted_contributions=weighted,
        dimension_contributions={
            dimension: DimensionContribution(raw_score=score, weight=DEFAULT_WEIGHTS[dimension], contribution=weighted[dimension])
            for dimension in DIMENSIONS
        },
        overall_score=score,
        status=resolved_status,
        performance_category=PerformanceCategory.GOOD if score >= 80 else PerformanceCategory.POOR,
        severity=Severity.NONE if resolved_status == EvaluationStatus.PASS else Severity.HIGH,
        weights=dict(DEFAULT_WEIGHTS),
    )


def make_confidence_result(confidence: float = 0.9) -> ConfidenceResult:
    return ConfidenceResult(
        confidence=confidence,
        confidence_score=int(round(confidence * 100)),
        level=ConfidenceLevel.HIGH if confidence >= 0.7 else ConfidenceLevel.LOW,
        threshold=0.7,
        above_threshold=confidence >= 0.7,
        human_review_required=confidence < 0.7,
        factors={"judge_confidence": confidence, "evidence_quality": confidence, "score_consistency": confidence, "context_completeness": confidence},
    )


def make_failure_result(
    failure_type: FailureType = FailureType.NONE,
    severity: Severity = Severity.NONE,
) -> FailureResult:
    detected = failure_type != FailureType.NONE
    return FailureResult(
        failure_detected=detected,
        failure_type=failure_type,
        severity=severity,
        confidence=0.9,
        evidence=[FailureEvidence(expected="Expected", actual="Actual", reason="Deterministic failure evidence.")]
        if detected
        else [],
        reason="Failure detected." if detected else "No failure detected.",
        recommended_action="Review failure." if detected else None,
    )


def make_review_decision(decision: ReviewDecisionType = ReviewDecisionType.ACCEPT, confidence: float = 0.9) -> ReviewDecision:
    return ReviewDecision(
        decision=decision,
        reason="Deterministic review decision.",
        review_required=decision != ReviewDecisionType.ACCEPT,
        review_priority=ReviewPriority.CRITICAL if decision == ReviewDecisionType.ESCALATE else ReviewPriority.LOW,
        confidence=confidence,
        triggers=[],
        primary_trigger=None,
        secondary_triggers=[],
        recommended_next_step=decision.value,
    )


class MockJudge:
    def __init__(self, result: JudgeResult | None = None, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.result = result or make_judge_result()
        self.error = error
        self.calls = calls

    async def evaluate(self, evaluation_input: EvaluationInput) -> JudgeResult:
        if self.calls is not None:
            self.calls.append("judge")
        if self.error is not None:
            raise self.error
        return self.result


class MockScoringEngine:
    def __init__(self, result: ScoreResult | None = None, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.result = result or make_score_result()
        self.error = error
        self.calls = calls

    def calculate(self, judge_result: JudgeResult, config=None) -> ScoreResult:
        if self.calls is not None:
            self.calls.append("score")
        if self.error is not None:
            raise self.error
        return self.result


class MockConfidenceEngine:
    def __init__(self, result: ConfidenceResult | None = None, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.result = result or make_confidence_result()
        self.error = error
        self.calls = calls

    def calculate(self, evaluation_input: EvaluationInput, judge_result: JudgeResult, score_result: ScoreResult, config=None) -> ConfidenceResult:
        if self.calls is not None:
            self.calls.append("confidence")
        if self.error is not None:
            raise self.error
        return self.result


class MockFailureDetector:
    def __init__(self, result: FailureResult | None = None, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.result = result or make_failure_result()
        self.error = error
        self.calls = calls

    def detect(self, evaluation_input: EvaluationInput, judge_result: JudgeResult, score_result: ScoreResult, confidence_result: ConfidenceResult, config=None) -> FailureResult:
        if self.calls is not None:
            self.calls.append("failure")
        if self.error is not None:
            raise self.error
        return self.result


class MockReviewEngine:
    def __init__(self, result: ReviewDecision | None = None, *, error: Exception | None = None, calls: list[str] | None = None) -> None:
        self.result = result or make_review_decision()
        self.error = error
        self.calls = calls
        self.evaluation_ids: list[str | None] = []

    def detect(self, evaluation_input: EvaluationInput, judge_result: JudgeResult, score_result: ScoreResult, confidence_result: ConfidenceResult, failure_result: FailureResult, config=None, *, evaluation_id: str | None = None) -> ReviewDecision:
        if self.calls is not None:
            self.calls.append("review")
        self.evaluation_ids.append(evaluation_id)
        if self.error is not None:
            raise self.error
        return self.result
