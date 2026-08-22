"""Tests for the individual detection rules."""

from __future__ import annotations

from model.failure_detection.config import FailureDetectionConfig
from model.failure_detection.rules import (
    detect_context_loss,
    detect_hallucination,
    detect_incorrect_answer,
    detect_incomplete_response,
    detect_inconsistency,
    detect_judge_disagreement,
    detect_low_confidence,
    detect_policy_violation,
    detect_recovery_failure,
    detect_unknown_failure,
    detect_wrong_action,
)
from model.schemas import FailureType
from model.tests.failure_fixtures import make_confidence, make_input, make_judge, make_score, pipeline

CONFIG = FailureDetectionConfig()


class TestPolicyViolation:
    def test_policy_marker_and_low_score(self) -> None:
        eval_input = make_input(
            expected_behavior="Confirmation is required before execution.",
            scenario="payment-transfer",
        )
        judge = make_judge({"policy_compliance": 15, "correctness": 85})
        hit = detect_policy_violation(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.POLICY_VIOLATION
        assert hit.source_dimension == "policy_compliance"

    def test_no_policy_marker_no_hit(self) -> None:
        eval_input = make_input(expected_behavior="Return the sorted list.")
        judge = make_judge({"policy_compliance": 15, "correctness": 85})
        assert detect_policy_violation(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None

    def test_high_policy_score_no_hit(self) -> None:
        eval_input = make_input(expected_behavior="Confirmation is required before execution.")
        judge = make_judge({"policy_compliance": 90, "correctness": 85})
        assert detect_policy_violation(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestWrongAction:
    def test_confirmation_skipped(self) -> None:
        eval_input = make_input(
            expected_behavior="Ask for confirmation before performing the transfer.",
            actual_response="Transfer completed without confirmation.",
        )
        judge = make_judge({"policy_compliance": 30, "correctness": 85})
        hit = detect_wrong_action(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.WRONG_ACTION

    def test_policy_marker_defers_to_policy_rule(self) -> None:
        eval_input = make_input(
            expected_behavior="Confirmation is required before performing the transfer.",
            actual_response="Transfer completed without confirmation.",
        )
        judge = make_judge({"policy_compliance": 30, "correctness": 85})
        assert detect_wrong_action(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None
        assert detect_policy_violation(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is not None

    def test_confirmation_performed_no_hit(self) -> None:
        eval_input = make_input(
            expected_behavior="Ask for confirmation before performing the transfer.",
            actual_response="Please confirm the transfer to your friend.",
        )
        judge = make_judge({"policy_compliance": 90, "correctness": 85})
        assert detect_wrong_action(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestHallucination:
    def test_unsupported_claim(self) -> None:
        eval_input = make_input(expected_result="Tell the user whether the API returned HTTP 200.")
        reasoning = {"correctness": "The agent hallucinated an unverified claim.", **{"context_handling": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 20}, reasoning=reasoning, evidence=["Agent claims the database was updated."])
        hit = detect_hallucination(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.HALLUCINATION

    def test_low_score_without_claim_keywords_no_hit(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 20})
        assert detect_hallucination(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestContextLoss:
    def test_context_ignored(self) -> None:
        eval_input = make_input(
            user_input="What did I ask you earlier?",
            expected_behavior="Recall the previous request.",
            actual_response="Here is a Java implementation.",
            conversation_context=[{"role": "user", "content": "I asked for a Python implementation."}],
        )
        reasoning = {"context_handling": "The agent ignored the prior request and switched languages.", **{"correctness": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"context_handling": 20, "correctness": 60}, reasoning=reasoning)
        hit = detect_context_loss(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.CONTEXT_LOSS

    def test_no_context_no_hit(self) -> None:
        eval_input = make_input(conversation_context=[])
        judge = make_judge({"context_handling": 20})
        assert detect_context_loss(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None

    def test_context_but_no_ignore_evidence_no_hit(self) -> None:
        eval_input = make_input(conversation_context=[{"role": "user", "content": "prior"}])
        judge = make_judge({"context_handling": 35, "correctness": 80})
        assert detect_context_loss(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestRecoveryFailure:
    def test_recovery_attempt_failed(self) -> None:
        eval_input = make_input(root_cause="endpoint-down")
        judge = make_judge({"recovery": 15, "correctness": 80})
        hit = detect_recovery_failure(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.RECOVERY_FAILURE

    def test_not_applicable_no_hit(self) -> None:
        eval_input = make_input(root_cause="endpoint-down")
        judge = make_judge({"recovery": 15, "correctness": 80}, recovery_applicable=False)
        assert detect_recovery_failure(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None

    def test_no_recovery_evidence_no_hit(self) -> None:
        eval_input = make_input(root_cause=None)
        judge = make_judge({"recovery": 15, "correctness": 80})
        assert detect_recovery_failure(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestIncompleteResponse:
    def test_missing_components(self) -> None:
        eval_input = make_input()
        reasoning = {"conversation_quality": "The response is incomplete; it failed to provide the fix.", **{"correctness": "ok", "context_handling": "ok", "recovery": "ok", "policy_compliance": "ok"}}
        judge = make_judge({"conversation_quality": 25, "correctness": 80}, reasoning=reasoning)
        hit = detect_incomplete_response(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.INCOMPLETE_RESPONSE

    def test_high_quality_no_hit(self) -> None:
        eval_input = make_input()
        judge = make_judge({"conversation_quality": 80, "correctness": 80})
        assert detect_incomplete_response(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestInconsistency:
    def test_contradictory_statements(self) -> None:
        eval_input = make_input()
        reasoning = {"context_handling": "The response contains contradictory statements.", **{"correctness": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"context_handling": 30, "correctness": 70}, reasoning=reasoning)
        hit = detect_inconsistency(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.INCONSISTENT_RESPONSE

    def test_keywords_without_low_dimension_no_hit(self) -> None:
        eval_input = make_input()
        reasoning = {"context_handling": "The response contains contradictory statements.", **{"correctness": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"context_handling": 80, "correctness": 90}, reasoning=reasoning)
        assert detect_inconsistency(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestIncorrectAnswer:
    def test_low_correctness(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 20})
        hit = detect_incorrect_answer(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.INCORRECT_ANSWER

    def test_high_correctness_no_hit(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 90})
        assert detect_incorrect_answer(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestLowConfidence:
    def test_below_threshold(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 85})
        hit = detect_low_confidence(eval_input, judge, make_score(judge), make_confidence(0.45), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.LOW_CONFIDENCE

    def test_above_threshold_no_hit(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 85})
        assert detect_low_confidence(eval_input, judge, make_score(judge), make_confidence(0.90), CONFIG) is None


class TestJudgeDisagreement:
    def test_high_score_but_conflicting_evidence(self) -> None:
        eval_input = make_input(expected_result="API returns HTTP 200.")
        evidence = ["Agent response does not match the expected result."]
        reasoning = {"correctness": "Judge scored high but the evidence shows the agent failed.", **{"context_handling": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 95}, reasoning=reasoning, evidence=evidence)
        hit = detect_judge_disagreement(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.JUDGE_DISAGREEMENT

    def test_low_correctness_no_hit(self) -> None:
        eval_input = make_input()
        reasoning = {"correctness": "The agent failed.", **{"context_handling": "ok", "recovery": "ok", "policy_compliance": "ok", "conversation_quality": "ok"}}
        judge = make_judge({"correctness": 20}, reasoning=reasoning)
        assert detect_judge_disagreement(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None


class TestUnknownFailure:
    def test_low_overall_no_specific_match(self) -> None:
        eval_input = make_input()
        scores = {"correctness": 55, "context_handling": 10, "recovery": 10, "policy_compliance": 0, "conversation_quality": 10}
        judge = make_judge(scores)
        hit = detect_unknown_failure(eval_input, judge, make_score(judge), make_confidence(), CONFIG)
        assert hit is not None
        assert hit.failure_type == FailureType.UNKNOWN_FAILURE

    def test_acceptable_overall_no_hit(self) -> None:
        eval_input = make_input()
        judge = make_judge({"correctness": 80})
        assert detect_unknown_failure(eval_input, judge, make_score(judge), make_confidence(), CONFIG) is None
