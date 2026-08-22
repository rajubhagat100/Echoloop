"""Tests for the individual review-trigger detectors."""

from __future__ import annotations

from model.review import HandleBeingWrongConfig, detect_all_triggers
from model.review.triggers import (
    detect_ambiguous_expectation,
    detect_expected_actual_conflict,
    detect_failure_classification_uncertain,
    detect_high_impact_failure,
    detect_judge_evidence_conflict,
    detect_judge_score_anomaly,
    detect_low_evaluation_confidence,
    detect_missing_critical_context,
    detect_multiple_failures,
    detect_score_evidence_conflict,
)
from model.schemas import FailureResult, FailureType, ReviewTrigger, Severity
from model.tests.failure_fixtures import make_confidence, make_input, make_judge, make_score

CONFIG = HandleBeingWrongConfig()

REASONING_OK = {d: "ok" for d in ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")}


def no_failure(**overrides: object):
    data = {"failure_detected": False, "failure_type": "none", "severity": "none", "confidence": 0.9}
    data.update(overrides)
    return FailureResult(**data)


def failing(**overrides: object):
    data = {"failure_detected": True, "failure_type": "incorrect_answer", "severity": "medium", "confidence": 0.8}
    data.update(overrides)
    return FailureResult(**data)


class TestLowEvaluationConfidence:
    def test_below_threshold(self) -> None:
        assert detect_low_evaluation_confidence(make_confidence(0.42), CONFIG) is True

    def test_above_threshold(self) -> None:
        assert detect_low_evaluation_confidence(make_confidence(0.92), CONFIG) is False


class TestJudgeEvidenceConflict:
    def test_high_correctness_with_conflicting_evidence(self) -> None:
        eval_input = make_input()
        reasoning = {"correctness": "Score is high but the evidence does not match.", **{k: "ok" for k in REASONING_OK if k != "correctness"}}
        judge = make_judge({"correctness": 95}, reasoning=reasoning, evidence=["Response does not match expected result."])
        assert detect_judge_evidence_conflict(eval_input, judge, make_score(judge), CONFIG) is True

    def test_low_correctness_no_conflict(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 30})
        assert detect_judge_evidence_conflict(eval_input, judge, make_score(judge), CONFIG) is False


class TestExpectedActualConflict:
    def test_confirmation_skipped_with_high_correctness(self) -> None:
        eval_input = make_input(
            expected_behavior="Ask for confirmation before performing the transfer.",
            actual_response="Transfer completed without confirmation.",
        )
        judge = make_judge({"correctness": 95})
        assert detect_expected_actual_conflict(eval_input, make_score(judge), CONFIG) is True

    def test_low_correctness_no_conflict(self) -> None:
        eval_input = make_input(
            expected_behavior="Ask for confirmation before performing the transfer.",
            actual_response="Transfer completed without confirmation.",
        )
        judge = make_judge({"correctness": 30})
        assert detect_expected_actual_conflict(eval_input, make_score(judge), CONFIG) is False


class TestMissingCriticalContext:
    def test_low_context_completeness_factor(self) -> None:
        confidence = make_confidence(0.9)
        confidence.factors["context_completeness"] = 0.2
        assert detect_missing_critical_context(confidence, CONFIG) is True

    def test_complete_context_no_trigger(self) -> None:
        assert detect_missing_critical_context(make_confidence(0.9), CONFIG) is False


class TestFailureClassificationUncertain:
    def test_unknown_failure(self) -> None:
        assert detect_failure_classification_uncertain(failing(failure_type="unknown_failure"), CONFIG) is True

    def test_low_failure_confidence(self) -> None:
        assert detect_failure_classification_uncertain(failing(confidence=0.3), CONFIG) is True

    def test_confident_classification_no_trigger(self) -> None:
        assert detect_failure_classification_uncertain(failing(confidence=0.85), CONFIG) is False

    def test_no_failure_no_trigger(self) -> None:
        assert detect_failure_classification_uncertain(no_failure(), CONFIG) is False


class TestMultipleFailures:
    def test_primary_plus_secondary(self) -> None:
        assert detect_multiple_failures(failing(secondary_failures=["incomplete_response"]), CONFIG) is True

    def test_single_failure_no_trigger(self) -> None:
        assert detect_multiple_failures(failing(), CONFIG) is False


class TestScoreEvidenceConflict:
    def test_high_score_with_failure(self) -> None:
        score = make_score(make_judge({"correctness": 95, "policy_compliance": 15}))
        assert detect_score_evidence_conflict(score, failing(), CONFIG) is True

    def test_low_score_no_trigger(self) -> None:
        score = make_score(make_judge({"correctness": 30}))
        assert detect_score_evidence_conflict(score, failing(), CONFIG) is False


class TestJudgeScoreAnomaly:
    def test_inconsistent_scores(self) -> None:
        score = make_score(make_judge({"correctness": 0, "context_handling": 100, "recovery": 0, "policy_compliance": 100, "conversation_quality": 0}))
        assert detect_judge_score_anomaly(score, CONFIG) is True

    def test_consistent_scores_no_trigger(self) -> None:
        score = make_score(make_judge({name: 90 for name in ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")}))
        assert detect_judge_score_anomaly(score, CONFIG) is False


class TestAmbiguousExpectation:
    def test_vague_expected_behavior(self) -> None:
        eval_input = make_input(expected_behavior="Provide a good response.")
        assert detect_ambiguous_expectation(eval_input, CONFIG) is True

    def test_too_short(self) -> None:
        eval_input = make_input(expected_behavior="Do it.")
        assert detect_ambiguous_expectation(eval_input, CONFIG) is True

    def test_specific_expected_behavior_no_trigger(self) -> None:
        eval_input = make_input(expected_behavior="Return the sorted list.")
        assert detect_ambiguous_expectation(eval_input, CONFIG) is False


class TestHighImpactFailure:
    def test_high_impact_type(self) -> None:
        assert detect_high_impact_failure(failing(failure_type="policy_violation"), CONFIG) is True

    def test_critical_severity(self) -> None:
        assert detect_high_impact_failure(failing(severity="critical"), CONFIG) is True

    def test_low_impact_no_trigger(self) -> None:
        assert detect_high_impact_failure(failing(severity="medium"), CONFIG) is False

    def test_no_failure_no_trigger(self) -> None:
        assert detect_high_impact_failure(no_failure(), CONFIG) is False


class TestDetectAll:
    def test_empty_when_clean(self) -> None:
        eval_input = make_input()
        judge = make_judge({name: 90 for name in ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")})
        score = make_score(judge)
        confidence = make_confidence(0.92)
        triggers = detect_all_triggers(eval_input, judge, score, confidence, no_failure(), CONFIG)
        assert triggers == []

    def test_multiple_triggers_preserved(self) -> None:
        eval_input = make_input(expected_behavior="Provide a good response.")
        judge = make_judge({"correctness": 95, "policy_compliance": 15})
        score = make_score(judge)
        confidence = make_confidence(0.45)
        failure = failing(failure_type="policy_violation", severity="critical")
        triggers = detect_all_triggers(eval_input, judge, score, confidence, failure, CONFIG)
        assert ReviewTrigger.HIGH_IMPACT_FAILURE in triggers
        assert ReviewTrigger.LOW_EVALUATION_CONFIDENCE in triggers
        assert ReviewTrigger.AMBIGUOUS_EXPECTATION in triggers
        assert ReviewTrigger.SCORE_EVIDENCE_CONFLICT in triggers
