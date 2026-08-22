"""Handle-Being-Wrong Engine (Module 6).

Decides whether an evaluation can be trusted or must be escalated because the
evaluator itself may be wrong. Consumes EvaluationInput + JudgeResult +
ScoreResult + ConfidenceResult + FailureResult and produces a ReviewDecision.

Deterministic and stateless; never invents a human verdict - it only selects
ACCEPT / HUMAN_REVIEW / RE_EVALUATE / INSUFFICIENT_EVIDENCE / ESCALATE.
"""

from __future__ import annotations

import hashlib

from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    FailureResult,
    FailureType,
    HumanReviewRequest,
    JudgeResult,
    OriginalEvaluation,
    ReEvaluationRequest,
    ReviewDecision,
    ReviewDecisionType,
    ReviewPriority,
    ReviewTrigger,
    ScoreResult,
)

from .config import HandleBeingWrongConfig
from .priority import resolve_review_priority
from .re_evaluation import INDEPENDENT_SECOND_PASS, build_re_evaluation_request
from .triggers import detect_all_triggers

_DECISION_NEXT_STEP: dict[ReviewDecisionType, str] = {
    ReviewDecisionType.ACCEPT: "Accept the evaluation result.",
    ReviewDecisionType.HUMAN_REVIEW: "Human review",
    ReviewDecisionType.RE_EVALUATE: "Re-evaluate with an independent second pass",
    ReviewDecisionType.INSUFFICIENT_EVIDENCE: "Collect missing information before deciding",
    ReviewDecisionType.ESCALATE: "Escalate for higher-level review",
}

_REVIEW_ACTIONS: dict[ReviewDecisionType, str] = {
    ReviewDecisionType.HUMAN_REVIEW: "Review the evaluation, triggers and evidence.",
    ReviewDecisionType.INSUFFICIENT_EVIDENCE: "Identify and supply the missing evaluation information.",
    ReviewDecisionType.ESCALATE: "Escalate for higher-level review and verification.",
}


class ReviewDecisionEngine:
    """Stateless handle-being-wrong engine. Safe to share across requests."""

    def detect(
        self,
        evaluation_input: EvaluationInput,
        judge_result: JudgeResult,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
        failure_result: FailureResult,
        config: HandleBeingWrongConfig | None = None,
        *,
        evaluation_id: str | None = None,
    ) -> ReviewDecision:
        """Decide whether this evaluation can be trusted."""

        cfg = config or HandleBeingWrongConfig()
        triggers = detect_all_triggers(
            evaluation_input, judge_result, score_result, confidence_result, failure_result, cfg
        )

        if not triggers:
            return self._accept(evaluation_input, score_result, confidence_result)

        primary = min(triggers, key=lambda trigger: cfg.trigger_priority.index(trigger))
        secondary = [trigger for trigger in triggers if trigger != primary]
        decision_type = cfg.trigger_decisions[primary]
        review_priority = resolve_review_priority(triggers, confidence_result.confidence, cfg)
        reason = cfg.trigger_reasons[primary]

        re_evaluation: ReEvaluationRequest | None = None
        if decision_type == ReviewDecisionType.RE_EVALUATE:
            re_evaluation = build_re_evaluation_request(
                reason=reason, trigger=primary, method=INDEPENDENT_SECOND_PASS
            )

        human_review: HumanReviewRequest | None = None
        if decision_type in (_REVIEW_ACTIONS):
            human_review = self._build_human_review_request(
                evaluation_input=evaluation_input,
                evaluation_id=evaluation_id,
                reason=reason,
                priority=review_priority,
                triggers=triggers,
                score_result=score_result,
                confidence_result=confidence_result,
                failure_result=failure_result,
                recommended_action=_REVIEW_ACTIONS[decision_type],
            )

        return ReviewDecision(
            decision=decision_type,
            reason=reason,
            review_required=True,
            review_priority=review_priority,
            confidence=confidence_result.confidence,
            triggers=triggers,
            primary_trigger=primary,
            secondary_triggers=secondary,
            original_result=OriginalEvaluation(
                status=score_result.status.value,
                score=score_result.overall_score,
            ),
            recommended_next_step=_DECISION_NEXT_STEP[decision_type],
            re_evaluation=re_evaluation,
            human_review=human_review,
        )

    @staticmethod
    def _accept(
        evaluation_input: EvaluationInput,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
    ) -> ReviewDecision:
        return ReviewDecision(
            decision=ReviewDecisionType.ACCEPT,
            reason="Evaluation is sufficiently reliable.",
            review_required=False,
            review_priority=ReviewPriority.LOW,
            confidence=confidence_result.confidence,
            triggers=[],
            primary_trigger=None,
            secondary_triggers=[],
            original_result=OriginalEvaluation(
                status=score_result.status.value,
                score=score_result.overall_score,
            ),
            recommended_next_step=_DECISION_NEXT_STEP[ReviewDecisionType.ACCEPT],
            re_evaluation=None,
            human_review=None,
        )

    @staticmethod
    def _build_human_review_request(
        *,
        evaluation_input: EvaluationInput,
        evaluation_id: str | None,
        reason: str,
        priority: ReviewPriority,
        triggers: list[ReviewTrigger],
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
        failure_result: FailureResult,
        recommended_action: str,
    ) -> HumanReviewRequest:
        digest = hashlib.sha1(evaluation_input.call_id.encode("utf-8")).hexdigest()[:10]
        failure_type = failure_result.failure_type if failure_result.failure_type != FailureType.NONE else None
        failure_severity = failure_result.severity if failure_result.failure_detected else None
        return HumanReviewRequest(
            review_id=f"review-{digest}",
            evaluation_id=evaluation_id,
            call_id=evaluation_input.call_id,
            reason=reason,
            priority=priority,
            triggers=triggers,
            original_status=score_result.status.value,
            original_score=score_result.overall_score,
            confidence=confidence_result.confidence,
            failure_type=failure_type,
            failure_severity=failure_severity,
            evidence=failure_result.evidence,
            recommended_action=recommended_action,
        )
