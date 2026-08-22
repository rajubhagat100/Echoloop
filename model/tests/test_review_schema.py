"""Schema tests for Module 6 review contracts."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.schemas import (
    HumanReviewCase,
    HumanReviewRequest,
    OriginalEvaluation,
    ReEvaluationRequest,
    ReviewDecision,
    ReviewDecisionType,
    ReviewPriority,
    ReviewTrigger,
)


class TestReviewDecision:
    @staticmethod
    def _base(**overrides: object) -> dict[str, object]:
        data: dict[str, object] = {
            "decision": "accept",
            "reason": "OK.",
            "review_required": False,
            "review_priority": "low",
            "confidence": 0.9,
            "triggers": [],
            "primary_trigger": None,
            "secondary_triggers": [],
            "original_result": {"status": "pass", "score": 90},
            "recommended_next_step": "Accept the evaluation result.",
        }
        data.update(overrides)
        return data

    def test_accept(self) -> None:
        result = ReviewDecision(**self._base())
        assert result.decision == ReviewDecisionType.ACCEPT
        assert result.review_required is False
        assert result.original_result is not None
        assert result.original_result.score == 90.0

    def test_human_review(self) -> None:
        result = ReviewDecision(
            **self._base(
                decision="human_review",
                reason="Low confidence.",
                review_required=True,
                review_priority="high",
                triggers=["low_evaluation_confidence"],
                primary_trigger="low_evaluation_confidence",
            )
        )
        assert result.decision == ReviewDecisionType.HUMAN_REVIEW
        assert result.primary_trigger == ReviewTrigger.LOW_EVALUATION_CONFIDENCE

    def test_accept_must_not_require_review(self) -> None:
        with pytest.raises(ValidationError):
            ReviewDecision(**self._base(review_required=True))

    def test_non_accept_must_require_review(self) -> None:
        with pytest.raises(ValidationError):
            ReviewDecision(
                **self._base(
                    decision="human_review",
                    reason="x",
                    review_required=False,
                    review_priority="high",
                    triggers=["low_evaluation_confidence"],
                    primary_trigger="low_evaluation_confidence",
                )
            )

    def test_primary_must_be_in_triggers(self) -> None:
        with pytest.raises(ValidationError):
            ReviewDecision(
                **self._base(
                    decision="human_review",
                    reason="x",
                    review_required=True,
                    review_priority="high",
                    triggers=["low_evaluation_confidence"],
                    primary_trigger="high_impact_failure",
                )
            )

    def test_bad_decision_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ReviewDecision(**self._base(decision="maybe"))

    def test_bad_priority_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ReviewDecision(**self._base(review_priority="urgent"))


class TestHumanReviewRequest:
    def test_valid(self) -> None:
        request = HumanReviewRequest(
            review_id="review-abc",
            evaluation_id="eval-1",
            call_id="CALL-1",
            reason="Judge evidence conflict.",
            priority="high",
            triggers=["judge_evidence_conflict"],
            original_status="pass",
            original_score=90.0,
            confidence=0.7,
        )
        assert request.priority == ReviewPriority.HIGH
        assert request.failure_type is None
        assert request.evidence == []

    def test_evaluation_id_optional(self) -> None:
        request = HumanReviewRequest(
            review_id="review-abc",
            call_id="CALL-1",
            reason="x",
            priority="low",
        )
        assert request.evaluation_id is None

    def test_evidence_accepts_failure_evidence(self) -> None:
        request = HumanReviewRequest(
            review_id="review-abc",
            call_id="CALL-1",
            reason="x",
            priority="high",
            evidence=[{"expected": "a", "actual": "b", "reason": "c"}],
        )
        assert len(request.evidence) == 1


class TestReEvaluationRequest:
    def test_valid(self) -> None:
        request = ReEvaluationRequest(
            re_evaluation_required=True,
            reason="Conflict.",
            recommended_method="independent_second_pass",
            trigger="judge_evidence_conflict",
        )
        assert request.trigger == ReviewTrigger.JUDGE_EVIDENCE_CONFLICT


class TestOriginalEvaluation:
    def test_valid(self) -> None:
        original = OriginalEvaluation(status="pass", score=84)
        assert original.score == 84.0


class TestHumanReviewCaseStillExists:
    def test_module1_contract_preserved(self) -> None:
        case = HumanReviewCase(
            case_id="HR-1",
            evaluation_id="E-1",
            call_id="C-1",
            agent_version="v1",
            reason="x",
            confidence=0.4,
            threshold=0.7,
        )
        assert case.status.value == "pending"
