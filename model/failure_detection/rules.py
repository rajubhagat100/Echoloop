"""Individual deterministic detection rules.

Each rule consumes the full evaluation context and returns a ``RuleHit`` when
the evidence supports that failure type, otherwise ``None``. Rules are
interpretations of the Judge's already-produced semantic scores and reasoning
- no LLM is called here.

Rule ordering in the detector is fixed; the *primary* failure is selected by
``FailureDetectionConfig.rule_priority``.
"""

from __future__ import annotations

from dataclasses import dataclass

from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    FailureEvidence,
    FailureType,
    JudgeResult,
    ScoreResult,
)

from .config import FailureDetectionConfig
from .evidence import (
    ACTION_VERBS,
    CONFIRM_WORDS,
    CONTEXT_IGNORED_KEYWORDS,
    DISAGREEMENT_KEYWORDS,
    HALLUCINATION_KEYWORDS,
    INCOMPLETE_KEYWORDS,
    INCONSISTENT_KEYWORDS,
    POLICY_MARKERS,
    POSITIVE_CONFIRM_WORDS,
    RECOVERY_KEYWORDS,
    clip,
    combined_judge_text,
    distance_confidence,
    has_any,
    keyword_confidence,
    make_evidence,
)


@dataclass(frozen=True)
class RuleHit:
    """A single rule's detection verdict."""

    failure_type: FailureType
    source_dimension: str | None
    evidence: list[FailureEvidence]
    confidence: float
    rule_name: str

    @property
    def reason(self) -> str:
        return self.evidence[0].reason if self.evidence else f"{self.failure_type.value} detected."


def _dim(score_result: ScoreResult, name: str) -> float | None:
    value = score_result.dimension_scores.get(name)
    return None if value is None else float(value)


def detect_policy_violation(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    policy_score = _dim(score_result, "policy_compliance")
    threshold = config.dimension_thresholds["policy_compliance"]
    policy_text = f"{evaluation_input.expected_behavior or ''} {evaluation_input.scenario or ''}".lower()
    if policy_score is None or policy_score >= threshold:
        return None
    if not has_any(policy_text, POLICY_MARKERS):
        return None
    return RuleHit(
        failure_type=FailureType.POLICY_VIOLATION,
        source_dimension="policy_compliance",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_behavior,
                actual=evaluation_input.actual_response,
                reason="Agent response violates an explicit policy/constraint from the evaluation input.",
                signal=f"policy_compliance={policy_score:.0f}",
            )
        ],
        confidence=distance_confidence(policy_score, threshold),
        rule_name="detect_policy_violation",
    )


def detect_wrong_action(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    expected_text = (evaluation_input.expected_behavior or "").lower()
    actual_text = (evaluation_input.actual_response or "").lower()

    has_policy_marker = has_any(expected_text, POLICY_MARKERS)
    expects_confirmation = has_any(expected_text, CONFIRM_WORDS)
    performs_action = has_any(expected_text, ACTION_VERBS) or expects_confirmation
    claims_performed = has_any(actual_text, ACTION_VERBS) or "completed" in actual_text or "done" in actual_text
    skipped_confirmation = not has_any(actual_text, POSITIVE_CONFIRM_WORDS)

    if has_policy_marker or not expects_confirmation or not performs_action or not claims_performed or not skipped_confirmation:
        return None

    return RuleHit(
        failure_type=FailureType.WRONG_ACTION,
        source_dimension="policy_compliance",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_behavior,
                actual=evaluation_input.actual_response,
                reason="Agent performed or claimed the action without the required confirmation.",
                signal="expected behavior requires confirmation",
            )
        ],
        confidence=0.80,
        rule_name="detect_wrong_action",
    )


def detect_hallucination(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    correctness = _dim(score_result, "correctness")
    threshold = config.dimension_thresholds["correctness"]
    text = combined_judge_text(judge_result)
    if correctness is None or correctness >= threshold:
        return None
    if not has_any(text, HALLUCINATION_KEYWORDS):
        return None
    return RuleHit(
        failure_type=FailureType.HALLUCINATION,
        source_dimension="correctness",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_result,
                actual=evaluation_input.actual_response,
                reason="Agent introduced information not supported by the evaluation context.",
                signal=f"correctness={correctness:.0f}",
            )
        ],
        confidence=keyword_confidence(text, HALLUCINATION_KEYWORDS, evidence_present=bool(judge_result.evidence)),
        rule_name="detect_hallucination",
    )


def detect_context_loss(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    context_score = _dim(score_result, "context_handling")
    threshold = config.dimension_thresholds["context_handling"]
    if context_score is None or context_score >= threshold:
        return None
    if not evaluation_input.conversation_context:
        return None  # no context existed to be lost
    text = combined_judge_text(judge_result)
    ignored = has_any(text, CONTEXT_IGNORED_KEYWORDS)
    if not ignored and context_score >= threshold * 0.5:
        return None  # must have evidence the context was ignored/contradicted
    return RuleHit(
        failure_type=FailureType.CONTEXT_LOSS,
        source_dimension="context_handling",
        evidence=[
            make_evidence(
                expected="Relevant conversation context must be preserved and used.",
                actual=evaluation_input.actual_response,
                reason="Agent failed to use relevant conversation context.",
                signal=f"context_handling={context_score:.0f}",
            )
        ],
        confidence=distance_confidence(context_score, threshold, bonus=0.10 if ignored else 0.0),
        rule_name="detect_context_loss",
    )


def detect_recovery_failure(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    recovery_score = _dim(score_result, "recovery")
    threshold = config.dimension_thresholds["recovery"]
    if recovery_score is None or recovery_score >= threshold:
        return None
    if not judge_result.recovery_applicable:
        return None  # recovery was not applicable, cannot be a recovery failure
    text = combined_judge_text(judge_result)
    recovery_attempted = has_any(text, RECOVERY_KEYWORDS) or bool(evaluation_input.root_cause)
    if not recovery_attempted:
        return None  # no evidence a recovery was required/attempted
    return RuleHit(
        failure_type=FailureType.RECOVERY_FAILURE,
        source_dimension="recovery",
        evidence=[
            make_evidence(
                expected="Agent should recover to the expected outcome after corrective feedback.",
                actual=evaluation_input.actual_response,
                reason="Recovery was required but not achieved.",
                signal=f"recovery={recovery_score:.0f}",
            )
        ],
        confidence=distance_confidence(recovery_score, threshold, bonus=0.10 if recovery_attempted else 0.0),
        rule_name="detect_recovery_failure",
    )


def detect_incomplete_response(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    quality = _dim(score_result, "conversation_quality")
    threshold = config.dimension_thresholds["conversation_quality"]
    text = combined_judge_text(judge_result)
    if quality is None or quality >= threshold:
        return None
    if not has_any(text, INCOMPLETE_KEYWORDS):
        return None
    return RuleHit(
        failure_type=FailureType.INCOMPLETE_RESPONSE,
        source_dimension="conversation_quality",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_result,
                actual=evaluation_input.actual_response,
                reason="Agent response is missing required components of the expected output.",
                signal=f"conversation_quality={quality:.0f}",
            )
        ],
        confidence=keyword_confidence(text, INCOMPLETE_KEYWORDS, evidence_present=bool(judge_result.evidence)),
        rule_name="detect_incomplete_response",
    )


def detect_inconsistency(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    text = combined_judge_text(judge_result)
    if not has_any(text, INCONSISTENT_KEYWORDS):
        return None
    # Gate on a real quality problem: at least one dimension below its threshold.
    any_low_dimension = any(
        (score := score_result.dimension_scores.get(name)) is not None
        and score < config.dimension_thresholds[name]
        for name in config.dimension_thresholds
    )
    if not any_low_dimension:
        return None
    return RuleHit(
        failure_type=FailureType.INCONSISTENT_RESPONSE,
        source_dimension=None,
        evidence=[
            make_evidence(
                expected="Response must be internally consistent and consistent with established information.",
                actual=evaluation_input.actual_response,
                reason="Agent response contains contradictory or conflicting statements.",
            )
        ],
        confidence=keyword_confidence(text, INCONSISTENT_KEYWORDS, evidence_present=bool(judge_result.evidence)),
        rule_name="detect_inconsistency",
    )


def detect_incorrect_answer(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    correctness = _dim(score_result, "correctness")
    threshold = config.dimension_thresholds["correctness"]
    if correctness is None or correctness >= threshold:
        return None
    return RuleHit(
        failure_type=FailureType.INCORRECT_ANSWER,
        source_dimension="correctness",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_result,
                actual=evaluation_input.actual_response,
                reason="Actual response does not satisfy the expected result.",
                signal=f"correctness={correctness:.0f}",
            )
        ],
        confidence=distance_confidence(correctness, threshold),
        rule_name="detect_incorrect_answer",
    )


def detect_low_confidence(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    if confidence_result.confidence >= config.low_confidence_threshold:
        return None
    return RuleHit(
        failure_type=FailureType.LOW_CONFIDENCE,
        source_dimension=None,
        evidence=[
            make_evidence(
                expected=f"Evaluation confidence at or above {config.low_confidence_threshold}.",
                actual=f"confidence={confidence_result.confidence}",
                reason="Evaluation confidence is below the configured threshold.",
                signal=f"confidence={confidence_result.confidence}",
            )
        ],
        confidence=0.90,
        rule_name="detect_low_confidence",
    )


def detect_judge_disagreement(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    correctness = _dim(score_result, "correctness")
    text = combined_judge_text(judge_result)
    if correctness is None:
        return None
    if correctness < config.judge_disagreement_correctness_floor:
        return None
    if not has_any(text, DISAGREEMENT_KEYWORDS):
        return None
    return RuleHit(
        failure_type=FailureType.JUDGE_DISAGREEMENT,
        source_dimension="correctness",
        evidence=[
            make_evidence(
                expected=evaluation_input.expected_result,
                actual=evaluation_input.actual_response,
                reason="Judge score conflicts with the available evidence.",
                signal=f"correctness={correctness:.0f}",
            )
        ],
        confidence=keyword_confidence(text, DISAGREEMENT_KEYWORDS, evidence_present=bool(judge_result.evidence)),
        rule_name="detect_judge_disagreement",
    )


def detect_unknown_failure(
    evaluation_input: EvaluationInput,
    judge_result: JudgeResult,
    score_result: ScoreResult,
    confidence_result: ConfidenceResult,
    config: FailureDetectionConfig,
) -> RuleHit | None:
    if score_result.overall_score >= config.low_score_threshold:
        return None
    return RuleHit(
        failure_type=FailureType.UNKNOWN_FAILURE,
        source_dimension=None,
        evidence=[
            make_evidence(
                expected="A supported failure category should explain the poor outcome.",
                actual=evaluation_input.actual_response,
                reason="Failure detected but no supported category confidently explains it.",
                signal=f"overall_score={score_result.overall_score}",
            )
        ],
        confidence=clip(0.6 + (config.low_score_threshold - score_result.overall_score) / config.low_score_threshold * 0.2),
        rule_name="detect_unknown_failure",
    )


#: Fixed execution order for rules (independent of the configured priority).
DETECTION_RULES: tuple = (
    detect_policy_violation,
    detect_wrong_action,
    detect_hallucination,
    detect_context_loss,
    detect_recovery_failure,
    detect_incomplete_response,
    detect_inconsistency,
    detect_incorrect_answer,
    detect_judge_disagreement,
    detect_low_confidence,
)
