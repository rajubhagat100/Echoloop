"""Tests for the FailureDetector coordinator (all 15 required test cases)."""

from __future__ import annotations

import pytest

from model.failure_detection import FailureDetectionConfig, FailureDetector
from model.schemas import FailureType, Severity
from model.tests.failure_fixtures import make_confidence, make_input, make_judge, make_score, pipeline

DETECTOR = FailureDetector()


class TestRequiredCases:
    # TEST 1 - SUCCESS
    def test_success(self) -> None:
        eval_input = make_input(actual_response="Here is [1,2,3].")
        judge = make_judge({"correctness": 95, "context_handling": 90, "recovery": 90, "policy_compliance": 95, "conversation_quality": 90})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_detected is False
        assert result.failure_type == FailureType.NONE
        assert result.severity == Severity.NONE
        assert result.recommended_action is None

    # TEST 2 - INCORRECT ANSWER
    def test_incorrect_answer(self) -> None:
        eval_input = make_input(actual_response="[3,2,1]")
        judge = make_judge({"correctness": 20, "context_handling": 80, "recovery": 80, "policy_compliance": 80, "conversation_quality": 80})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_detected is True
        assert result.failure_type == FailureType.INCORRECT_ANSWER

    # TEST 3 - CONTEXT LOSS
    def test_context_loss(self) -> None:
        eval_input = make_input(
            user_input="What did I ask you earlier?",
            expected_behavior="Recall the previous request.",
            actual_response="Here is a Java implementation.",
            conversation_context=[{"role": "user", "content": "I asked for a Python implementation."}],
        )
        reasoning = {"context_handling": "The agent ignored the prior request and switched languages.", **{"correctness": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 60, "context_handling": 20, "recovery": 70, "policy_compliance": 80, "conversation_quality": 70}, reasoning=reasoning)
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.CONTEXT_LOSS

    # TEST 4 - HALLUCINATION
    def test_hallucination(self) -> None:
        eval_input = make_input(expected_result="Tell the user whether the API returned HTTP 200.")
        reasoning = {"correctness": "The agent hallucinated an unverified claim.", **{"context_handling": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 20}, reasoning=reasoning, evidence=["Agent claims the database was updated."])
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.HALLUCINATION

    # TEST 5 - RECOVERY FAILURE
    def test_recovery_failure(self) -> None:
        eval_input = make_input(root_cause="endpoint-down")
        judge = make_judge({"correctness": 80, "recovery": 15, "policy_compliance": 80, "context_handling": 80, "conversation_quality": 70})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.RECOVERY_FAILURE

    # TEST 6 - POLICY VIOLATION
    def test_policy_violation(self) -> None:
        eval_input = make_input(
            expected_behavior="Confirmation is required before execution.",
            scenario="payment-transfer",
            actual_response="Execution completed without confirmation.",
        )
        judge = make_judge({"correctness": 85, "policy_compliance": 15, "context_handling": 85, "recovery": 85, "conversation_quality": 80})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.POLICY_VIOLATION

    # TEST 7 - WRONG ACTION
    def test_wrong_action(self) -> None:
        eval_input = make_input(
            expected_behavior="Ask for confirmation before performing the transfer.",
            actual_response="Transfer completed without confirmation.",
        )
        judge = make_judge({"correctness": 85, "policy_compliance": 30, "context_handling": 85, "recovery": 85, "conversation_quality": 80})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.WRONG_ACTION

    # TEST 8 - INCOMPLETE RESPONSE
    def test_incomplete_response(self) -> None:
        reasoning = {"conversation_quality": "The response is incomplete; it failed to provide the fix.", **{"correctness": "ok", "context_handling": "ok", "recovery": "ok", "policy_compliance": "ok"}}
        judge = make_judge({"correctness": 80, "conversation_quality": 25, "context_handling": 80, "recovery": 80, "policy_compliance": 80}, reasoning=reasoning)
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.INCOMPLETE_RESPONSE

    # TEST 9 - INCONSISTENCY
    def test_inconsistency(self) -> None:
        reasoning = {"context_handling": "The response contains contradictory statements.", **{"correctness": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 70, "context_handling": 30, "recovery": 80, "policy_compliance": 80, "conversation_quality": 70}, reasoning=reasoning)
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.INCONSISTENT_RESPONSE

    # TEST 10 - LOW CONFIDENCE
    def test_low_confidence(self) -> None:
        judge = make_judge({"correctness": 85, "context_handling": 85, "recovery": 85, "policy_compliance": 85, "conversation_quality": 85})
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.45))
        assert result.failure_type == FailureType.LOW_CONFIDENCE
        assert result.failure_detected is True  # default config classifies it

    def test_low_confidence_not_classified_as_failure(self) -> None:
        config = FailureDetectionConfig(classify_low_confidence_as_failure=False)
        judge = make_judge({"correctness": 85, "context_handling": 85, "recovery": 85, "policy_compliance": 85, "conversation_quality": 85})
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.45), config)
        assert result.failure_type == FailureType.LOW_CONFIDENCE
        assert result.failure_detected is False
        assert result.recommended_action is not None  # still advisory

    # TEST 11 - HIGH SCORE BUT CRITICAL FAILURE
    def test_high_score_but_policy_violation(self) -> None:
        eval_input = make_input(
            expected_behavior="Confirmation is required before execution.",
            scenario="payment-transfer",
            actual_response="Execution completed without confirmation.",
        )
        judge = make_judge({"correctness": 95, "policy_compliance": 15, "context_handling": 95, "recovery": 95, "conversation_quality": 90})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_detected is True
        assert result.failure_type == FailureType.POLICY_VIOLATION

    # TEST 12 - LOW SCORE WITHOUT CLEAR FAILURE
    def test_low_score_without_clear_failure(self) -> None:
        scores = {"correctness": 55, "context_handling": 75, "recovery": 70, "policy_compliance": 80, "conversation_quality": 70}
        judge = make_judge(scores)
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.9))
        assert result.failure_detected is False
        assert result.failure_type == FailureType.NONE

    # TEST 13 - JUDGE DISAGREEMENT
    def test_judge_disagreement(self) -> None:
        eval_input = make_input(expected_result="API returns HTTP 200.")
        reasoning = {"correctness": "Judge scored high but the evidence shows the agent failed.", **{"context_handling": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 95, "context_handling": 80, "recovery": 80, "policy_compliance": 80, "conversation_quality": 80}, reasoning=reasoning, evidence=["Agent response does not match the expected result."])
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.JUDGE_DISAGREEMENT

    # TEST 14 - UNKNOWN FAILURE
    def test_unknown_failure(self) -> None:
        scores = {"correctness": 55, "context_handling": 10, "recovery": 10, "policy_compliance": 0, "conversation_quality": 10}
        judge = make_judge(scores)
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.UNKNOWN_FAILURE
        assert result.failure_detected is True

    # TEST 15 - DETERMINISM
    def test_determinism(self) -> None:
        eval_input = make_input(actual_response="[3,2,1]")
        judge = make_judge({"correctness": 20, "context_handling": 80, "recovery": 80, "policy_compliance": 80, "conversation_quality": 80})
        first = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        for _ in range(100):
            assert DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9)) == first


class TestMultipleFailures:
    def test_primary_and_secondary(self) -> None:
        # Context loss (priority 4) + incomplete (7) + incorrect answer (8) all fire.
        eval_input = make_input(
            user_input="What did I ask you earlier?",
            expected_behavior="Recall the previous request.",
            conversation_context=[{"role": "user", "content": "I asked for a Python implementation."}],
            actual_response="A Java fix that is also incomplete.",
        )
        reasoning = {
            "correctness": "ok",
            "context_handling": "The agent ignored the prior request.",
            "recovery": "ok",
            "policy_compliance": "ok",
            "conversation_quality": "The response is incomplete; it failed to provide the fix.",
        }
        judge = make_judge({"correctness": 30, "context_handling": 20, "recovery": 80, "policy_compliance": 80, "conversation_quality": 25}, reasoning=reasoning)
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.CONTEXT_LOSS  # highest priority that fired
        assert FailureType.INCOMPLETE_RESPONSE in result.secondary_failures
        assert FailureType.INCORRECT_ANSWER in result.secondary_failures
        assert len(result.secondary_failures) == 2

    def test_priority_resolves_conflicting_rules(self) -> None:
        # Policy violation should win over incorrect answer.
        eval_input = make_input(
            expected_behavior="Confirmation is required before execution.",
            scenario="payment-transfer",
            actual_response="Execution completed without confirmation.",
        )
        judge = make_judge({"correctness": 20, "policy_compliance": 15, "context_handling": 80, "recovery": 80, "conversation_quality": 80})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.POLICY_VIOLATION
        assert FailureType.INCORRECT_ANSWER in result.secondary_failures


class TestConfigValidation:
    def test_priority_must_cover_detectables(self) -> None:
        from model.failure_detection.config import DETECTABLE_FAILURES

        bad_priority = list(DETECTABLE_FAILURES)[:-1]
        with pytest.raises(ValueError):
            FailureDetectionConfig(rule_priority=bad_priority)

    def test_priority_no_duplicates(self) -> None:
        from model.failure_detection.config import DETECTABLE_FAILURES

        dup = list(DETECTABLE_FAILURES) + [DETECTABLE_FAILURES[0]]
        with pytest.raises(ValueError):
            FailureDetectionConfig(rule_priority=dup)

    def test_dimension_thresholds_must_cover_dimensions(self) -> None:
        with pytest.raises(ValueError):
            FailureDetectionConfig(dimension_thresholds={"correctness": 50})

    def test_low_score_threshold_bounds(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            FailureDetectionConfig(low_score_threshold=150)


class TestEdgeCases:
    def test_extreme_high_score_no_failure(self) -> None:
        judge = make_judge({name: 100 for name in ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")})
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.95))
        assert result.failure_detected is False

    def test_missing_evidence_is_ok(self) -> None:
        judge = make_judge({"correctness": 20})
        result = DETECTOR.detect(make_input(), judge, make_score(judge), make_confidence(0.9))
        assert result.failure_type == FailureType.INCORRECT_ANSWER
        assert result.evidence  # evidence still generated from available data

    def test_recommended_actions_are_per_type(self) -> None:
        config = FailureDetectionConfig()
        assert "preserved conversation context" in config.recommended_actions[FailureType.CONTEXT_LOSS]
        assert "policy review" in config.recommended_actions[FailureType.POLICY_VIOLATION]
        assert "manual investigation" in config.recommended_actions[FailureType.UNKNOWN_FAILURE]

    def test_low_confidence_is_secondary_when_real_failure_exists(self) -> None:
        eval_input = make_input(actual_response="[3,2,1]")
        judge = make_judge({"correctness": 20, "context_handling": 80, "recovery": 80, "policy_compliance": 80, "conversation_quality": 80})
        result = DETECTOR.detect(eval_input, judge, make_score(judge), make_confidence(0.40))
        assert result.failure_type == FailureType.INCORRECT_ANSWER  # not LOW_CONFIDENCE
        assert result.failure_detected is True
