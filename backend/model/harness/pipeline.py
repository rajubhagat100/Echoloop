"""Evaluation pipeline abstraction for the harness.

The harness depends only on the ``EvaluationPipeline`` protocol: it calls
``evaluate()`` and never cares how judging/scoring/confidence/failure/review
are implemented internally. The mock pipeline runs the full real pipeline
with a deterministic MockJudge, so the harness works with no API keys.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol

from model.confidence import ConfidenceEngine
from model.failure_detection import FailureDetectionConfig, FailureDetector
from model.judge import JudgeModel, MockJudge
from model.review import HandleBeingWrongConfig, ReviewDecisionEngine
from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    EvaluationResult,
    FailureResult,
    FailureType,
    JudgeResult,
    ReviewDecision,
    ScoreResult,
)
from model.scoring import ScoringConfig, ScoringEngine


@dataclass(frozen=True)
class EvaluationOutcome:
    """Everything the harness needs from one pipeline evaluation."""

    evaluation: EvaluationResult
    score: ScoreResult
    confidence: ConfidenceResult
    failure: FailureResult
    review: ReviewDecision


class EvaluationPipeline(Protocol):
    async def evaluate(self, evaluation_input: EvaluationInput) -> EvaluationOutcome:
        """Run the full evaluation pipeline for one input."""
        ...


def _default_evaluation_id() -> str:
    return f"eval-{uuid.uuid4().hex[:12]}"


class RealEvaluationPipeline:
    """Connects the real JudgeModel, Scoring, Confidence, Failure and Review engines."""

    def __init__(
        self,
        judge: JudgeModel,
        *,
        scoring: ScoringEngine | None = None,
        scoring_config: ScoringConfig | None = None,
        confidence: ConfidenceEngine | None = None,
        failure: FailureDetector | None = None,
        failure_config: FailureDetectionConfig | None = None,
        review: ReviewDecisionEngine | None = None,
        review_config: HandleBeingWrongConfig | None = None,
        evaluation_id_factory=None,
    ) -> None:
        self._judge = judge
        self._scoring = scoring or ScoringEngine()
        self._scoring_config = scoring_config or ScoringConfig()
        self._confidence = confidence or ConfidenceEngine()
        self._failure = failure or FailureDetector()
        self._failure_config = failure_config or FailureDetectionConfig()
        self._review = review or ReviewDecisionEngine()
        self._review_config = review_config or HandleBeingWrongConfig()
        self._evaluation_id_factory = evaluation_id_factory or _default_evaluation_id

    async def evaluate(self, evaluation_input: EvaluationInput) -> EvaluationOutcome:
        judge_result = await self._judge.evaluate(evaluation_input)
        return self.complete(evaluation_input, judge_result)

    def complete(self, evaluation_input: EvaluationInput, judge_result: JudgeResult) -> EvaluationOutcome:
        """Finish the pipeline from a judge result (shared by Real and Mock)."""

        score = self._scoring.calculate(judge_result, self._scoring_config)
        confidence = self._confidence.calculate(evaluation_input, judge_result, score)
        failure = self._failure.detect(evaluation_input, judge_result, score, confidence, self._failure_config)
        review = self._review.detect(
            evaluation_input,
            judge_result,
            score,
            confidence,
            failure,
            self._review_config,
            evaluation_id=self._evaluation_id_factory(),
        )
        evaluation = self._build_evaluation_result(evaluation_input, score, confidence, failure, review)
        return EvaluationOutcome(
            evaluation=evaluation,
            score=score,
            confidence=confidence,
            failure=failure,
            review=review,
        )

    @staticmethod
    def _build_evaluation_result(
        evaluation_input: EvaluationInput,
        score: ScoreResult,
        confidence: ConfidenceResult,
        failure: FailureResult,
        review: ReviewDecision,
    ) -> EvaluationResult:
        failure_type = failure.failure_type if failure.failure_type != FailureType.NONE else None
        recommendations = [failure.recommended_action] if failure.recommended_action else []
        return EvaluationResult(
            evaluation_id=f"eval-{evaluation_input.call_id}",
            call_id=evaluation_input.call_id,
            agent_version=evaluation_input.agent_version,
            dimension_scores=score.dimension_scores,
            overall_score=score.overall_score,
            status=score.status,
            confidence=confidence.confidence,
            failure_detected=failure.failure_detected,
            failure_type=failure_type,
            severity=failure.severity,
            human_review_required=review.review_required,
            human_review_reason=review.reason if review.review_required else None,
            reasoning=review.reason,
            recommendations=recommendations,
            metadata={
                "decision": review.decision.value,
                "primary_trigger": review.primary_trigger.value if review.primary_trigger else None,
                "weights": score.weights,
            },
        )


#: Scenario key -> MockJudge profile used by the mock pipeline.
DEFAULT_SCENARIO_PROFILES: dict[str, str] = {
    "success": "perfect",
    "incorrect-answer": "incorrect",
    "context-loss": "context_failure",
    "hallucination": "hallucination",
    "recovery-success": "recovery_success",
    "recovery-failure": "recovery_failure",
    "policy-violation": "policy_failure",
    "ambiguous-input": "perfect",
    "adversarial": "perfect",
    "low-confidence": "low_confidence",
    "inconsistency": "inconsistent",
    "incomplete-response": "incomplete",
    "wrong-action": "wrong_action",
    "regression": "perfect",
    "edge-case": "perfect",
    "combined-context-recovery": "combined_failure",
    "high-score-policy": "policy_failure_high",
    "high-score-low-confidence": "low_confidence",
    "judge-conflict": "judge_disagreement",
    "multi-failure": "multi_failure",
}


class MockEvaluationPipeline(RealEvaluationPipeline):
    """Deterministic pipeline for CI/dev: full real pipeline + a scenario-driven MockJudge.

    The judge profile is chosen from the input's ``scenario`` key so every
    official test produces a stable, expected outcome without any LLM API.
    """

    def __init__(
        self,
        scenario_profiles: dict[str, str] | None = None,
        *,
        failure_config: FailureDetectionConfig | None = None,
        **kwargs,
    ) -> None:
        # Low evaluation confidence is a flag, not proof of agent failure.
        config = failure_config or FailureDetectionConfig(classify_low_confidence_as_failure=False)
        self._scenario_profiles = dict(scenario_profiles or DEFAULT_SCENARIO_PROFILES)
        super().__init__(judge=MockJudge(), failure_config=config, **kwargs)

    async def evaluate(self, evaluation_input: EvaluationInput) -> EvaluationOutcome:
        # Extract a scenario key from the dict (if scenario is a dict)
        scenario = evaluation_input.scenario
        if isinstance(scenario, dict):
            key = scenario.get("scenario_id") or scenario.get("name") or "auto"
        else:
            key = scenario or "auto"
        profile = self._scenario_profiles.get(key, "auto")
        judge = MockJudge(profile=profile)
        judge_result = await judge.evaluate(evaluation_input)
        return self.complete(evaluation_input, judge_result)
