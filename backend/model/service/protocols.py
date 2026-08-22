"""Provider protocols consumed by EvaluationService."""

from __future__ import annotations

from typing import Protocol

from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    FailureResult,
    JudgeResult,
    ReviewDecision,
    ScoreResult,
)


class JudgeProvider(Protocol):
    async def evaluate(self, evaluation_input: EvaluationInput) -> JudgeResult:
        ...


class ScoringProvider(Protocol):
    def calculate(self, judge_result: JudgeResult, config=None) -> ScoreResult:
        ...


class ConfidenceProvider(Protocol):
    def calculate(self, evaluation_input: EvaluationInput, judge_result: JudgeResult, score_result: ScoreResult, config=None) -> ConfidenceResult:
        ...


class FailureDetectionProvider(Protocol):
    def detect(
        self,
        evaluation_input: EvaluationInput,
        judge_result: JudgeResult,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
        config=None,
    ) -> FailureResult:
        ...


class ReviewDecisionProvider(Protocol):
    def detect(
        self,
        evaluation_input: EvaluationInput,
        judge_result: JudgeResult,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
        failure_result: FailureResult,
        config=None,
        *,
        evaluation_id: str | None = None,
    ) -> ReviewDecision:
        ...
