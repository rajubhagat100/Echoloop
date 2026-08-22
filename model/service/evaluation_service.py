"""EvaluationService - Module 9 pipeline orchestrator."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable

from model.harness.pipeline import EvaluationOutcome
from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    EvaluationResult,
    EvaluationStatus,
    FailureResult,
    FailureType,
    JudgeResult,
    ReviewDecision,
    ScoreResult,
    Severity,
)

from .config import EvaluationServiceConfig
from .errors import build_error
from .protocols import (
    ConfidenceProvider,
    FailureDetectionProvider,
    JudgeProvider,
    ReviewDecisionProvider,
    ScoringProvider,
)
from .status import derive_evaluation_status

logger = logging.getLogger(__name__)


class EvaluationService:
    """One interface over Judge -> Score -> Confidence -> Failure -> Review."""

    def __init__(
        self,
        *,
        judge_model: JudgeProvider,
        scoring_engine: ScoringProvider,
        confidence_engine: ConfidenceProvider,
        failure_detector: FailureDetectionProvider,
        review_engine: ReviewDecisionProvider,
        config: EvaluationServiceConfig | None = None,
        scoring_config: Any = None,
        confidence_config: Any = None,
        failure_config: Any = None,
        review_config: Any = None,
        evaluation_id_factory: Callable[[EvaluationInput], str] | None = None,
    ) -> None:
        self._judge_model = judge_model
        self._scoring_engine = scoring_engine
        self._confidence_engine = confidence_engine
        self._failure_detector = failure_detector
        self._review_engine = review_engine
        self._config = config or EvaluationServiceConfig()
        self._scoring_config = scoring_config
        self._confidence_config = confidence_config
        self._failure_config = failure_config
        self._review_config = review_config
        self._evaluation_id_factory = evaluation_id_factory or self._default_evaluation_id

    async def evaluate(self, evaluation_input: EvaluationInput) -> EvaluationResult:
        """Run the complete evaluation pipeline and return one structured result."""

        started = datetime.now(timezone.utc)
        start_counter = time.perf_counter()
        stage_times: dict[str, int] = {}
        errors = []
        judge_result: JudgeResult | None = None
        score_result: ScoreResult | None = None
        confidence_result: ConfidenceResult | None = None
        failure_result: FailureResult | None = None
        review_decision: ReviewDecision | None = None

        try:
            evaluation_input = EvaluationInput.model_validate(evaluation_input)
        except Exception as exc:  # noqa: BLE001 - service returns structured errors
            evaluation_id = "eval-invalid-input"
            errors.append(build_error("validation", exc, recoverable=False))
            return self._build_result(evaluation_id, evaluation_input, started, start_counter, None, None, None, None, None, errors, stage_times)

        evaluation_id = self._evaluation_id_factory(evaluation_input)
        self._log("evaluation_started", evaluation_id, call_id=evaluation_input.call_id, agent_version=evaluation_input.agent_version)

        try:
            judge_result = await self._time_async("judge", stage_times, self._judge_model.evaluate(evaluation_input))
            self._log("judge_completed", evaluation_id)

            score_result = self._time("scoring", stage_times, lambda: self._scoring_engine.calculate(judge_result, self._scoring_config))
            self._log("scoring_completed", evaluation_id)

            confidence_result = self._time(
                "confidence",
                stage_times,
                lambda: self._confidence_engine.calculate(evaluation_input, judge_result, score_result, self._confidence_config),
            )
            self._log("confidence_completed", evaluation_id)

            failure_result = self._time(
                "failure_detection",
                stage_times,
                lambda: self._failure_detector.detect(
                    evaluation_input,
                    judge_result,
                    score_result,
                    confidence_result,
                    self._failure_config,
                ),
            )
            self._log("failure_detection_completed", evaluation_id)

            review_decision = self._time(
                "review",
                stage_times,
                lambda: self._review_engine.detect(
                    evaluation_input,
                    judge_result,
                    score_result,
                    confidence_result,
                    failure_result,
                    self._review_config,
                    evaluation_id=evaluation_id,
                ),
            )
            self._log("review_decision_completed", evaluation_id)
        except Exception as exc:  # noqa: BLE001 - dependencies must surface structured errors
            stage = self._failed_stage(judge_result, score_result, confidence_result, failure_result, review_decision)
            errors.append(build_error(stage, exc, recoverable=True))
            self._log("evaluation_failed", evaluation_id, stage=stage, error_type=type(exc).__name__)

        result = self._build_result(
            evaluation_id,
            evaluation_input,
            started,
            start_counter,
            judge_result,
            score_result,
            confidence_result,
            failure_result,
            review_decision,
            errors,
            stage_times,
        )
        if errors:
            return result
        self._log("evaluation_completed", evaluation_id, status=result.overall_status.value if result.overall_status else result.status.value)
        return result

    def _build_result(
        self,
        evaluation_id: str,
        evaluation_input: EvaluationInput,
        started: datetime,
        start_counter: float,
        judge_result: JudgeResult | None,
        score_result: ScoreResult | None,
        confidence_result: ConfidenceResult | None,
        failure_result: FailureResult | None,
        review_decision: ReviewDecision | None,
        errors,
        stage_times: dict[str, int],
    ) -> EvaluationResult:
        completed = datetime.now(timezone.utc)
        execution_time_ms = int((time.perf_counter() - start_counter) * 1000)
        status = derive_evaluation_status(
            score_result=score_result,
            failure_result=failure_result,
            review_decision=review_decision,
            has_errors=bool(errors),
        )
        failure_type = None
        if failure_result is not None and failure_result.failure_type != FailureType.NONE:
            failure_type = failure_result.failure_type
        recommendations = []
        if failure_result is not None and failure_result.recommended_action:
            recommendations.append(failure_result.recommended_action)
        return EvaluationResult(
            evaluation_id=evaluation_id,
            call_id=evaluation_input.call_id,
            agent_version=evaluation_input.agent_version,
            dimension_scores=score_result.dimension_scores if score_result else {},
            overall_score=score_result.overall_score if score_result else 0.0,
            status=status,
            confidence=confidence_result.confidence if confidence_result else 0.0,
            failure_detected=failure_result.failure_detected if failure_result else False,
            failure_type=failure_type,
            severity=failure_result.severity if failure_result else (score_result.severity if score_result else Severity.NONE),
            human_review_required=review_decision.review_required if review_decision else False,
            human_review_reason=review_decision.reason if review_decision and review_decision.review_required else None,
            reasoning=review_decision.reason if review_decision else "",
            recommendations=recommendations,
            timestamp=completed,
            input_metadata=dict(evaluation_input.metadata),
            judge_result=judge_result,
            score_result=score_result,
            confidence_result=confidence_result,
            failure_result=failure_result,
            review_decision=review_decision,
            overall_status=status,
            started_at=started,
            completed_at=completed,
            execution_time_ms=execution_time_ms,
            service_version=self._config.service_version,
            errors=errors,
            metadata={"stage_times_ms": stage_times, "error_policy": self._config.error_policy.value},
        )

    @staticmethod
    async def _time_async(stage: str, stage_times: dict[str, int], awaitable):
        start = time.perf_counter()
        try:
            return await awaitable
        finally:
            stage_times[stage] = int((time.perf_counter() - start) * 1000)

    @staticmethod
    def _time(stage: str, stage_times: dict[str, int], func):
        start = time.perf_counter()
        try:
            return func()
        finally:
            stage_times[stage] = int((time.perf_counter() - start) * 1000)

    @staticmethod
    def _failed_stage(judge_result, score_result, confidence_result, failure_result, review_decision) -> str:
        if judge_result is None:
            return "judge"
        if score_result is None:
            return "scoring"
        if confidence_result is None:
            return "confidence"
        if failure_result is None:
            return "failure_detection"
        if review_decision is None:
            return "review"
        return "evaluation"

    def _default_evaluation_id(self, evaluation_input: EvaluationInput) -> str:
        return f"{self._config.evaluation_id_prefix}-{evaluation_input.call_id}"

    def _log(self, event: str, evaluation_id: str, **fields) -> None:
        if self._config.log_stage_events:
            logger.info(event, extra={"evaluation_id": evaluation_id, **fields})


class EvaluationPipelineAdapter:
    """Module 7-compatible pipeline adapter backed by EvaluationService."""

    def __init__(self, service: EvaluationService) -> None:
        self._service = service

    async def evaluate(self, evaluation_input: EvaluationInput) -> EvaluationOutcome:
        result = await self._service.evaluate(evaluation_input)
        if result.errors:
            raise RuntimeError("; ".join(f"{error.stage}: {error.message}" for error in result.errors))
        if not result.score_result or not result.confidence_result or not result.failure_result or not result.review_decision:
            raise RuntimeError("EvaluationService returned incomplete successful result")
        return EvaluationOutcome(
            evaluation=result,
            score=result.score_result,
            confidence=result.confidence_result,
            failure=result.failure_result,
            review=result.review_decision,
        )
