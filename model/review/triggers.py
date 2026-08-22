"""Deterministic trigger detection for the handle-being-wrong engine.

Each function returns True when the corresponding review trigger fires. All
logic is deterministic and reads only the evaluation artifacts already
produced by Modules 2-5 - no LLM call.
"""

from __future__ import annotations

from model.confidence.consistency import calculate_score_consistency
from model.failure_detection.evidence import (
    ACTION_VERBS,
    CONFIRM_WORDS,
    DISAGREEMENT_KEYWORDS,
    POSITIVE_CONFIRM_WORDS,
    combined_judge_text,
    has_any,
)
from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    FailureResult,
    FailureType,
    JudgeResult,
    ReviewTrigger,
    ScoreResult,
    Severity,
)

from .config import HandleBeingWrongConfig


def detect_low_evaluation_confidence(
    confidence_result: ConfidenceResult, config: HandleBeingWrongConfig
) -> bool:
    return confidence_result.confidence < config.confidence_threshold


def detect_judge_evidence_conflict(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    config: HandleBeingWrongConfig,
) -> bool:
    """Judge scored correctness high but its own evidence/reasoning signals failure."""
    correctness = score_result.dimension_scores.get("correctness")
    if correctness is None or correctness < config.conflict_correctness_floor:
        return False
    return has_any(combined_judge_text(judge_result), DISAGREEMENT_KEYWORDS)


def detect_expected_actual_conflict(
    evaluation_input: EvaluationInput,
    score_result: ScoreResult,
    config: HandleBeingWrongConfig,
) -> bool:
    """Expected requires confirmation but the agent claimed the action anyway,
    and the judge still scored correctness high."""
    correctness = score_result.dimension_scores.get("correctness")
    if correctness is None or correctness < config.conflict_correctness_floor:
        return False
    expected = (evaluation_input.expected_behavior or "").lower()
    actual = (evaluation_input.actual_response or "").lower()
    expects_confirmation = has_any(expected, CONFIRM_WORDS)
    claims_performed = has_any(actual, ACTION_VERBS) or "completed" in actual or "done" in actual
    confirmation_absent = not has_any(actual, POSITIVE_CONFIRM_WORDS)
    return expects_confirmation and claims_performed and confirmation_absent


def detect_missing_critical_context(
    confidence_result: ConfidenceResult, config: HandleBeingWrongConfig
) -> bool:
    completeness = confidence_result.factors.get("context_completeness", 1.0)
    return completeness < config.missing_context_threshold


def detect_failure_classification_uncertain(
    failure_result: FailureResult, config: HandleBeingWrongConfig
) -> bool:
    if failure_result.failure_type == FailureType.UNKNOWN_FAILURE:
        return True
    return failure_result.failure_detected and failure_result.confidence < config.failure_confidence_threshold


def detect_multiple_failures(failure_result: FailureResult, config: HandleBeingWrongConfig) -> bool:
    if not failure_result.failure_detected:
        return False
    total = 1 + len(failure_result.secondary_failures)
    return total >= config.min_multiple_failures


def detect_score_evidence_conflict(
    score_result: ScoreResult, failure_result: FailureResult, config: HandleBeingWrongConfig
) -> bool:
    """High overall score alongside a detected failure."""
    if not failure_result.failure_detected:
        return False
    return score_result.overall_score >= config.high_score_threshold


def detect_judge_score_anomaly(
    score_result: ScoreResult, config: HandleBeingWrongConfig
) -> bool:
    consistency = calculate_score_consistency(score_result.dimension_scores)
    return consistency < config.score_anomaly_threshold


def detect_ambiguous_expectation(
    evaluation_input: EvaluationInput, config: HandleBeingWrongConfig
) -> bool:
    expected = (evaluation_input.expected_behavior or "").strip()
    if not expected:
        return True
    if len(expected) < config.ambiguous_expectation_min_length:
        return True
    lowered = expected.lower()
    return any(word in lowered for word in config.ambiguous_words)


def detect_high_impact_failure(
    failure_result: FailureResult, config: HandleBeingWrongConfig
) -> bool:
    if not failure_result.failure_detected:
        return False
    if failure_result.failure_type in config.high_impact_types:
        return True
    return failure_result.severity >= config.high_impact_severity


def detect_all_triggers(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    failure_result: FailureResult,
    config: HandleBeingWrongConfig,
) -> list[ReviewTrigger]:
    """Run every trigger and return the ones that fired (fixed order)."""
    fired: list[ReviewTrigger] = []
    checks: tuple[tuple[ReviewTrigger, bool], ...] = (
        (ReviewTrigger.HIGH_IMPACT_FAILURE, detect_high_impact_failure(failure_result, config)),
        (ReviewTrigger.MISSING_CRITICAL_CONTEXT, detect_missing_critical_context(confidence_result, config)),
        (ReviewTrigger.JUDGE_EVIDENCE_CONFLICT, detect_judge_evidence_conflict(evaluation_input, judge_result, score_result, config)),
        (ReviewTrigger.EXPECTED_ACTUAL_CONFLICT, detect_expected_actual_conflict(evaluation_input, score_result, config)),
        (ReviewTrigger.SCORE_EVIDENCE_CONFLICT, detect_score_evidence_conflict(score_result, failure_result, config)),
        (ReviewTrigger.AMBIGUOUS_EXPECTATION, detect_ambiguous_expectation(evaluation_input, config)),
        (ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN, detect_failure_classification_uncertain(failure_result, config)),
        (ReviewTrigger.MULTIPLE_FAILURES, detect_multiple_failures(failure_result, config)),
        (ReviewTrigger.LOW_EVALUATION_CONFIDENCE, detect_low_evaluation_confidence(confidence_result, config)),
        (ReviewTrigger.JUDGE_SCORE_ANOMALY, detect_judge_score_anomaly(score_result, config)),
    )
    for trigger, fired_bool in checks:
        if fired_bool:
            fired.append(trigger)
    return fired
