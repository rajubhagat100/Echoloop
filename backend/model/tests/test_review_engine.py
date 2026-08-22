"""Tests for the ReviewDecisionEngine (all 15 required test cases)."""

from __future__ import annotations

import pytest

from model.review import HandleBeingWrongConfig, ReviewDecisionEngine
from model.schemas import (
    FailureResult,
    FailureType,
    ReviewDecisionType,
    ReviewPriority,
    ReviewTrigger,
    Severity,
)
from model.tests.failure_fixtures import make_confidence, make_input, make_judge, make_score

ENGINE = ReviewDecisionEngine()
CONFIG = HandleBeingWrongConfig()

DIMS = ("correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality")


def no_failure():
    return FailureResult(failure_detected=False, confidence=0.9)


def run(
    eval_input,
    scores,
    *,
    reasoning=None,
    evidence=None,
    judge_confidence=0.9,
    eval_confidence=0.9,
    failure=None,
    config=None,
):
    judge = make_judge(scores, reasoning=reasoning, evidence=evidence, confidence=judge_confidence)
    score = make_score(judge)
    confidence = make_confidence(eval_confidence)
    failure = failure or no_failure()
    return ENGINE.detect(eval_input, judge, score, confidence, failure, config or CONFIG)


def clean_scores(**overrides):
    return {name: overrides.get(name, 90.0) for name in DIMS}


class TestRequiredCases:
    # TEST 1 - high confidence + no conflict -> ACCEPT
    def test_accept(self) -> None:
        decision = run(make_input(), clean_scores(), eval_confidence=0.92)
        assert decision.decision == ReviewDecisionType.ACCEPT
        assert decision.review_required is False
        assert decision.triggers == []
        assert decision.human_review is None

    # TEST 2 - low confidence -> HUMAN_REVIEW
    def test_low_confidence(self) -> None:
        decision = run(make_input(), clean_scores(), eval_confidence=0.42)
        assert decision.decision == ReviewDecisionType.HUMAN_REVIEW
        assert decision.review_required is True
        assert decision.primary_trigger == ReviewTrigger.LOW_EVALUATION_CONFIDENCE
        assert decision.human_review is not None

    # TEST 3 - judge/evidence conflict -> RE_EVALUATE
    def test_judge_evidence_conflict(self) -> None:
        reasoning = {"correctness": "Judge scored high but the evidence does not match.", **{k: "ok" for k in DIMS if k != "correctness"}}
        decision = run(
            make_input(),
            clean_scores(correctness=95),
            reasoning=reasoning,
            evidence=["Response does not match the expected result."],
        )
        assert decision.decision == ReviewDecisionType.RE_EVALUATE
        assert decision.primary_trigger == ReviewTrigger.JUDGE_EVIDENCE_CONFLICT
        assert decision.re_evaluation is not None
        assert decision.re_evaluation.re_evaluation_required is True

    # TEST 4 - missing critical context -> INSUFFICIENT_EVIDENCE
    def test_missing_critical_context(self) -> None:
        confidence = make_confidence(0.9)
        confidence.factors["context_completeness"] = 0.2
        judge = make_judge(clean_scores())
        decision = ENGINE.detect(make_input(), judge, make_score(judge), confidence, no_failure())
        assert decision.decision == ReviewDecisionType.INSUFFICIENT_EVIDENCE
        assert decision.primary_trigger == ReviewTrigger.MISSING_CRITICAL_CONTEXT

    # TEST 5 - critical failure -> ESCALATE
    def test_critical_failure(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="policy_violation", severity="critical", confidence=0.9)
        decision = run(make_input(), clean_scores(policy_compliance=10), failure=failure)
        assert decision.decision == ReviewDecisionType.ESCALATE
        assert decision.primary_trigger == ReviewTrigger.HIGH_IMPACT_FAILURE
        assert decision.review_priority == ReviewPriority.CRITICAL

    # TEST 6 - unknown failure -> FAILURE_CLASSIFICATION_UNCERTAIN
    def test_unknown_failure(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="unknown_failure", severity="high", confidence=0.6)
        decision = run(make_input(), clean_scores(correctness=55, context_handling=55, recovery=55, policy_compliance=55, conversation_quality=55), failure=failure)  # overall < 70 avoids SCORE_EVIDENCE_CONFLICT
        assert decision.primary_trigger == ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN
        assert decision.decision == ReviewDecisionType.RE_EVALUATE

    # TEST 7 - multiple failures -> MULTIPLE_FAILURES
    def test_multiple_failures(self) -> None:
        failure = FailureResult(
            failure_detected=True,
            failure_type="context_loss",
            severity="medium",
            confidence=0.8,
            secondary_failures=["incomplete_response", "incorrect_answer"],
        )
        decision = run(make_input(), clean_scores(context_handling=20, recovery=40), failure=failure)  # overall < 70
        assert ReviewTrigger.MULTIPLE_FAILURES in decision.triggers
        assert decision.primary_trigger == ReviewTrigger.MULTIPLE_FAILURES
        assert decision.decision == ReviewDecisionType.HUMAN_REVIEW

    # TEST 8 - score/evidence conflict -> SCORE_EVIDENCE_CONFLICT
    def test_score_evidence_conflict(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="incorrect_answer", severity="medium", confidence=0.8)
        decision = run(make_input(), clean_scores(correctness=50), failure=failure)  # overall >= 70 while failure detected
        assert decision.primary_trigger == ReviewTrigger.SCORE_EVIDENCE_CONFLICT
        assert decision.decision == ReviewDecisionType.RE_EVALUATE

    # TEST 9 - ambiguous expectation -> INSUFFICIENT_EVIDENCE
    def test_ambiguous_expectation(self) -> None:
        decision = run(make_input(expected_behavior="Provide a good response."), clean_scores())
        assert decision.decision == ReviewDecisionType.INSUFFICIENT_EVIDENCE
        assert decision.primary_trigger == ReviewTrigger.AMBIGUOUS_EXPECTATION

    # TEST 10 - high score + critical policy failure -> ESCALATE
    def test_high_score_critical_policy_failure(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="policy_violation", severity="critical", confidence=0.9)
        decision = run(make_input(), clean_scores(policy_compliance=50, correctness=95, context_handling=95, recovery=95, conversation_quality=90), failure=failure)
        assert decision.decision == ReviewDecisionType.ESCALATE
        assert decision.original_result is not None
        assert decision.original_result.score >= 80.0  # overall still high

    # TEST 11 - low score + high confidence + clear evidence -> ACCEPT
    def test_low_score_high_confidence_accepted(self) -> None:
        decision = run(make_input(), clean_scores(correctness=45), eval_confidence=0.95)
        assert decision.decision == ReviewDecisionType.ACCEPT
        assert decision.review_required is False

    # TEST 12 - high score + low confidence -> HUMAN_REVIEW
    def test_high_score_low_confidence(self) -> None:
        decision = run(make_input(), clean_scores(), eval_confidence=0.40)
        assert decision.decision == ReviewDecisionType.HUMAN_REVIEW
        assert decision.original_result.score >= 80.0
        assert decision.primary_trigger == ReviewTrigger.LOW_EVALUATION_CONFIDENCE

    # TEST 13 - high confidence + contradictory evidence -> RE_EVALUATE
    def test_high_confidence_contradictory_evidence(self) -> None:
        reasoning = {"correctness": "Score is high but the evidence does not match.", **{k: "ok" for k in DIMS if k != "correctness"}}
        decision = run(
            make_input(expected_result="API returns HTTP 200."),
            clean_scores(correctness=95),
            reasoning=reasoning,
            evidence=["Expected HTTP 200 but the agent said HTTP 500; response does not match."],
            judge_confidence=0.95,
            eval_confidence=0.95,
        )
        assert decision.decision == ReviewDecisionType.RE_EVALUATE
        assert decision.primary_trigger == ReviewTrigger.JUDGE_EVIDENCE_CONFLICT

    # TEST 14 - multiple triggers: primary/secondary/decision/priority
    def test_multiple_triggers(self) -> None:
        reasoning = {"correctness": "Judge scored high but the evidence does not match.", **{k: "ok" for k in DIMS if k != "correctness"}}
        failure = FailureResult(failure_detected=True, failure_type="unknown_failure", severity="high", confidence=0.9)
        decision = run(
            make_input(),
            clean_scores(correctness=95),
            reasoning=reasoning,
            evidence=["does not match"],
            eval_confidence=0.45,
            failure=failure,
        )
        # primary = highest priority fired. LOW_EVALUATION_CONFIDENCE and
        # FAILURE_CLASSIFICATION_UNCERTAIN and JUDGE_EVIDENCE_CONFLICT all fire;
        # JUDGE_EVIDENCE_CONFLICT is higher priority than the other two.
        assert decision.primary_trigger == ReviewTrigger.JUDGE_EVIDENCE_CONFLICT
        assert ReviewTrigger.LOW_EVALUATION_CONFIDENCE in decision.secondary_triggers
        assert ReviewTrigger.FAILURE_CLASSIFICATION_UNCERTAIN in decision.secondary_triggers
        assert decision.decision == ReviewDecisionType.RE_EVALUATE
        assert decision.review_priority == ReviewPriority.HIGH
        assert decision.review_required is True
        assert decision.re_evaluation is not None
        assert decision.human_review is None  # RE_EVALUATE produces a re-evaluation request, not a human review

    # TEST 15 - determinism
    def test_determinism(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="policy_violation", severity="critical", confidence=0.9)
        scores = clean_scores(policy_compliance=10)
        confidence = make_confidence(0.45)
        eval_input = make_input()

        def run_once():
            judge = make_judge(scores)
            score = make_score(judge)
            return ENGINE.detect(eval_input, judge, score, confidence, failure)

        def comparable(decision):
            return decision.model_dump(exclude={"created_at": True, "human_review": {"created_at": True}})

        first = comparable(run_once())
        for _ in range(100):
            assert comparable(run_once()) == first


class TestHumanReviewRequestContent:
    def test_review_request_fields(self) -> None:
        failure = FailureResult(
            failure_detected=True,
            failure_type="policy_violation",
            severity="critical",
            confidence=0.9,
            evidence=[{"expected": "Confirm before executing.", "actual": "Executed immediately.", "reason": "Skipped confirmation."}],
        )
        decision = run(make_input(), clean_scores(policy_compliance=10), eval_confidence=0.4, failure=failure)
        assert decision.human_review is not None
        request = decision.human_review
        assert request.review_id.startswith("review-")
        assert request.call_id == "CALL-F"
        assert request.priority == ReviewPriority.CRITICAL
        assert request.failure_type == FailureType.POLICY_VIOLATION
        assert request.failure_severity == Severity.CRITICAL
        assert len(request.evidence) == 1
        assert request.original_score == decision.original_result.score

    def test_review_request_deterministic_id(self) -> None:
        failure = FailureResult(failure_detected=True, failure_type="policy_violation", severity="critical", confidence=0.9)
        a = run(make_input(), clean_scores(policy_compliance=10), eval_confidence=0.4, failure=failure)
        b = run(make_input(), clean_scores(policy_compliance=10), eval_confidence=0.4, failure=failure)
        assert a.human_review.review_id == b.human_review.review_id


class TestPrincipleLowConfidenceIsNotFailure:
    def test_low_confidence_does_not_mean_agent_failed(self) -> None:
        # Agent scored high; only the evaluation is uncertain.
        decision = run(make_input(), clean_scores(), eval_confidence=0.40)
        assert decision.original_result.score >= 80.0
        assert decision.decision == ReviewDecisionType.HUMAN_REVIEW
        # The review request must NOT claim an agent failure.
        assert decision.human_review is not None
        assert decision.human_review.failure_type is None
