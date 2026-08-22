"""Final status derivation for EvaluationService."""

from __future__ import annotations

from model.schemas import EvaluationStatus, FailureResult, ReviewDecision, ReviewDecisionType, ScoreResult


def derive_evaluation_status(
    *,
    score_result: ScoreResult | None,
    failure_result: FailureResult | None,
    review_decision: ReviewDecision | None,
    has_errors: bool = False,
) -> EvaluationStatus:
    """Apply deterministic priority: ERROR > review states > FAIL > PASS."""

    if has_errors:
        return EvaluationStatus.ERROR
    if review_decision is not None:
        if review_decision.decision == ReviewDecisionType.ESCALATE:
            return EvaluationStatus.ESCALATED
        if review_decision.decision == ReviewDecisionType.INSUFFICIENT_EVIDENCE:
            return EvaluationStatus.INSUFFICIENT_EVIDENCE
        if review_decision.decision == ReviewDecisionType.RE_EVALUATE:
            return EvaluationStatus.RE_EVALUATION_REQUIRED
        if review_decision.decision == ReviewDecisionType.HUMAN_REVIEW:
            return EvaluationStatus.REVIEW_REQUIRED
    if failure_result is not None and failure_result.failure_detected:
        return EvaluationStatus.FAIL
    if score_result is not None and score_result.status == EvaluationStatus.FAIL:
        return EvaluationStatus.FAIL
    return EvaluationStatus.PASS


__all__ = ["EvaluationStatus", "derive_evaluation_status"]
