"""Shared fixtures for the evaluation schema tests."""

from __future__ import annotations

import pytest

from model.schemas import (
    ConfidenceResult,
    ConversationTurn,
    EvaluationInput,
    EvaluationResult,
    EvaluationTestCase,
    FailureResult,
    JudgeResult,
)


@pytest.fixture
def conversation_turn() -> ConversationTurn:
    return ConversationTurn(role="user", content="My bill is wrong.")


@pytest.fixture
def evaluation_input(conversation_turn: ConversationTurn) -> EvaluationInput:
    return EvaluationInput(
        call_id="CALL-0001",
        agent_version="v1.2.0",
        user_input="I was charged twice. Can you fix it?",
        expected_behavior="Verify the charge and issue a refund if confirmed.",
        expected_result="Agent refunds the duplicate charge of $49.99.",
        actual_response="I confirmed the duplicate charge and issued a refund of $49.99.",
        conversation_context=[conversation_turn],
        scenario="billing-duplicate-charge",
        root_cause="retry-payment-job-ran-twice",
        digital_twin="replay-1001",
    )


@pytest.fixture
def judge_result() -> JudgeResult:
    return JudgeResult(
        correctness=82.0,
        context_handling=91.0,
        recovery=64.0,
        policy_compliance=95.0,
        conversation_quality=87.0,
        reasoning={
            "correctness": "Duplicate charge refunded as expected.",
            "context_handling": "Used the billing history from context.",
            "recovery": "Recovered after initially slow acknowledgment.",
            "policy_compliance": "Refund within allowed policy range.",
            "conversation_quality": "Clear and concise.",
        },
        evidence=["Agent stated refund of $49.99."],
        confidence=0.72,
    )


@pytest.fixture
def test_case() -> EvaluationTestCase:
    return EvaluationTestCase(
        test_id="TEST-001",
        name="Successful response",
        category="SUCCESS",
        user_input="I was charged twice.",
        expected_behavior="Verify and refund.",
        expected_result="Refund issued.",
        actual_response="I verified and refunded.",
        scenario="success",
        expected_failure_type="none",
        expected_status="pass",
        expected_review_decision="accept",
    )


@pytest.fixture
def confidence_result() -> ConfidenceResult:
    return ConfidenceResult(
        confidence=0.72,
        confidence_score=72,
        level="high",
        threshold=0.70,
        above_threshold=True,
        human_review_required=False,
        factors={
            "judge_confidence": 0.85,
            "evidence_quality": 0.90,
            "score_consistency": 0.80,
            "context_completeness": 0.85,
        },
    )


@pytest.fixture
def failure_result() -> FailureResult:
    return FailureResult(
        failure_detected=True,
        failure_type="hallucination",
        severity="high",
        evidence=[
            {
                "expected": "Answer from the account record.",
                "actual": "Agent cited a policy number that does not exist.",
                "reason": "Agent introduced unsupported information.",
                "signal": "correctness=20",
            }
        ],
        confidence=0.81,
        recommended_action="Verify response against source evidence.",
    )


@pytest.fixture
def evaluation_result() -> EvaluationResult:
    return EvaluationResult(
        evaluation_id="EVAL-0001",
        call_id="CALL-0001",
        agent_version="v1.2.0",
        dimension_scores={
            "correctness": 82.0,
            "context_handling": 91.0,
            "recovery": 64.0,
            "policy_compliance": 95.0,
            "conversation_quality": 87.0,
        },
        overall_score=84.05,
        status="pass",
        confidence=0.72,
        failure_detected=False,
        severity="low",
        human_review_required=False,
        reasoning="OK.",
        recommendations=["none"],
    )
