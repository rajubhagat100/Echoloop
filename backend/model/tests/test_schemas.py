"""Unit tests for the Module 1 evaluation schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.schemas import (
    ConfidenceResult,
    ConversationTurn,
    EvaluationInput,
    EvaluationResult,
    EvaluationTestCase,
    EvaluationTestResult,
    FailureResult,
    FailureType,
    HumanReviewCase,
    JudgeInput,
    JudgeResult,
    RegressionResult,
    ScoreResult,
    Severity,
    TestRunResult,
    VersionResult,
)
from model.schemas.dimensions import DEFAULT_WEIGHTS, DIMENSIONS


class TestEvaluationInput:
    def test_valid_input(self, evaluation_input: EvaluationInput) -> None:
        assert evaluation_input.call_id == "CALL-0001"
        assert evaluation_input.agent_version == "v1.2.0"
        assert len(evaluation_input.conversation_context) == 1
        assert evaluation_input.scenario == "billing-duplicate-charge"

    def test_minimal_input(self) -> None:
        inp = EvaluationInput(
            call_id="C-1",
            agent_version="v1",
            user_input="hi",
            expected_behavior="greet",
            expected_result="hello",
            actual_response="hello",
        )
        assert inp.conversation_context == []
        assert inp.scenario == {}
        assert inp.metadata == {}

    @pytest.mark.parametrize(
        "field",
        ["call_id", "agent_version", "user_input", "expected_behavior", "expected_result", "actual_response"],
    )
    def test_required_field_missing(self, field: str) -> None:
        data = {
            "call_id": "C-1",
            "agent_version": "v1",
            "user_input": "hi",
            "expected_behavior": "greet",
            "expected_result": "hello",
            "actual_response": "hello",
        }
        del data[field]
        with pytest.raises(ValidationError):
            EvaluationInput(**data)

    @pytest.mark.parametrize("field", ["call_id", "user_input"])
    def test_empty_string_rejected(self, field: str) -> None:
        data = {
            "call_id": "C-1",
            "agent_version": "v1",
            "user_input": "hi",
            "expected_behavior": "greet",
            "expected_result": "hello",
            "actual_response": "hello",
        }
        data[field] = ""
        with pytest.raises(ValidationError):
            EvaluationInput(**data)

    def test_invalid_turn_role_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationInput(
                call_id="C-1",
                agent_version="v1",
                user_input="hi",
                expected_behavior="greet",
                expected_result="hello",
                actual_response="hello",
                conversation_context=[ConversationTurn(role="browser", content="nope")],
            )


class TestConversationTurn:
    def test_valid_turns(self) -> None:
        for role in ("user", "agent", "system"):
            turn = ConversationTurn(role=role, content="x")
            assert turn.role == role

    def test_empty_content_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConversationTurn(role="user", content="")

    def test_bad_role_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConversationTurn(role="moderator", content="x")


class TestJudgeResult:
    REASONING = {
        "correctness": "correct",
        "context_handling": "used context",
        "recovery": "recovered",
        "policy_compliance": "compliant",
        "conversation_quality": "clear",
    }

    @staticmethod
    def _base(**overrides: object) -> dict[str, object]:
        data: dict[str, object] = {
            "correctness": 82.0,
            "context_handling": 91.0,
            "recovery": 64.0,
            "policy_compliance": 95.0,
            "conversation_quality": 87.0,
            "reasoning": TestJudgeResult.REASONING,
            "evidence": ["Agent confirmed the refund."],
            "confidence": 0.72,
        }
        data.update(overrides)
        return data

    def test_to_dimension_scores(self, judge_result: JudgeResult) -> None:
        scores = judge_result.to_dimension_scores()
        assert set(scores) == set(DIMENSIONS)
        assert scores["correctness"] == 82.0

    def test_valid_with_reasoning_dict(self) -> None:
        result = JudgeResult(**self._base())
        assert result.reasoning["correctness"] == "correct"
        assert result.evidence == ["Agent confirmed the refund."]

    def test_reasoning_missing_key_rejected(self) -> None:
        reasoning = dict(self.REASONING)
        del reasoning["recovery"]
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(reasoning=reasoning))

    def test_reasoning_as_string_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(reasoning="plain string"))

    def test_score_out_of_range_high_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(correctness=101))

    def test_score_out_of_range_low_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(correctness=-5))

    def test_confidence_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(confidence=1.5))

    def test_missing_reasoning_rejected(self) -> None:
        data = self._base()
        del data["reasoning"]
        with pytest.raises(ValidationError):
            JudgeResult(**data)

    def test_recovery_applicable_requires_score(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(recovery=None, recovery_applicable=True))

    def test_recovery_not_applicable_requires_none(self) -> None:
        with pytest.raises(ValidationError):
            JudgeResult(**self._base(recovery=64.0, recovery_applicable=False))

    def test_recovery_not_applicable_valid(self) -> None:
        result = JudgeResult(**self._base(recovery=None, recovery_applicable=False))
        assert result.recovery is None
        assert result.recovery_applicable is False
        assert result.to_dimension_scores()["recovery"] is None


class TestScoreResult:
    DIMS = {
        "correctness": 82.0,
        "context_handling": 91.0,
        "recovery": 64.0,
        "policy_compliance": 95.0,
        "conversation_quality": 87.0,
    }

    @staticmethod
    def _base(**overrides: object) -> dict[str, object]:
        contributions = {name: score * DEFAULT_WEIGHTS[name] for name, score in TestScoreResult.DIMS.items()}
        data: dict[str, object] = {
            "dimension_scores": dict(TestScoreResult.DIMS),
            "weighted_contributions": contributions,
            "dimension_contributions": {
                name: {
                    "raw_score": TestScoreResult.DIMS[name],
                    "weight": DEFAULT_WEIGHTS[name],
                    "contribution": contributions[name],
                }
                for name in TestScoreResult.DIMS
            },
            "overall_score": 84.05,
            "status": "pass",
            "performance_category": "good",
            "severity": "low",
            "weights": DEFAULT_WEIGHTS,
            "pass_threshold": 70.0,
            "rounding_precision": 2,
        }
        data.update(overrides)
        return data

    def test_valid_score_result(self) -> None:
        result = ScoreResult(**self._base())
        assert result.status.value == "pass"
        assert result.performance_category.value == "good"

    def test_missing_dimension_rejected(self) -> None:
        dims = dict(self.DIMS)
        del dims["recovery"]
        with pytest.raises(ValidationError):
            ScoreResult(**self._base(dimension_scores=dims))

    def test_extra_dimension_rejected(self) -> None:
        dims = dict(self.DIMS)
        dims["extra"] = 1.0
        with pytest.raises(ValidationError):
            ScoreResult(**self._base(dimension_scores=dims))

    def test_invalid_status_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScoreResult(**self._base(status="maybe"))

    def test_invalid_category_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScoreResult(**self._base(performance_category="superb"))

    def test_mismatched_breakdown_rejected(self) -> None:
        contributions = {
            name: score * DEFAULT_WEIGHTS[name]
            for name, score in TestScoreResult.DIMS.items()
            if name != "recovery"
        }
        with pytest.raises(ValidationError):
            ScoreResult(**self._base(weighted_contributions=contributions))


class TestConfidenceResult:
    @staticmethod
    def _base(**overrides: object) -> dict[str, object]:
        data: dict[str, object] = {
            "confidence": 0.72,
            "confidence_score": 72,
            "level": "high",
            "threshold": 0.70,
            "above_threshold": True,
            "human_review_required": False,
            "factors": {"judge_confidence": 0.85},
        }
        data.update(overrides)
        return data

    def test_high_confidence(self, confidence_result: ConfidenceResult) -> None:
        assert confidence_result.above_threshold is True
        assert confidence_result.human_review_required is False
        assert confidence_result.confidence_score == 72

    def test_low_confidence_requires_review(self) -> None:
        result = ConfidenceResult(**self._base(confidence=0.41, above_threshold=False, human_review_required=True))
        assert result.above_threshold is False
        assert result.human_review_required is True
        assert result.level.value == "high"

    def test_threshold_edge_equal_high(self) -> None:
        result = ConfidenceResult(**self._base(confidence=0.70, above_threshold=True))
        assert result.above_threshold is True

    def test_default_threshold(self) -> None:
        result = ConfidenceResult(**self._base(confidence=0.9))
        assert result.threshold == 0.70

    def test_confidence_score_consistency(self) -> None:
        result = ConfidenceResult(**self._base(confidence=0.82, confidence_score=82))
        assert result.confidence_score == 82

    def test_invalid_level_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConfidenceResult(**self._base(level="extreme"))

    def test_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConfidenceResult(**self._base(confidence=1.1))


class TestFailureResult:
    def test_valid_failure(self, failure_result: FailureResult) -> None:
        assert failure_result.failure_detected is True
        assert failure_result.failure_type == FailureType.HALLUCINATION
        assert failure_result.severity == Severity.HIGH
        assert failure_result.recommended_action == "Verify response against source evidence."
        assert failure_result.primary_failure == FailureType.HALLUCINATION

    def test_no_failure(self) -> None:
        result = FailureResult(failure_detected=False, confidence=0.9)
        assert result.failure_type == FailureType.NONE
        assert result.severity == Severity.NONE
        assert result.recommended_action is None
        assert result.evidence == []

    def test_detected_with_none_type_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, confidence=0.5)

    def test_invalid_failure_type_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, failure_type="crashed", confidence=0.5)

    def test_invalid_severity_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, failure_type="hallucination", severity="explosive", confidence=0.5)

    def test_evidence_structured(self, failure_result: FailureResult) -> None:
        item = failure_result.evidence[0]
        assert item.expected == "Answer from the account record."
        assert item.actual == "Agent cited a policy number that does not exist."
        assert item.signal == "correctness=20"
        assert "does not exist" in item.to_text()

    def test_evidence_texts(self) -> None:
        result = FailureResult(
            failure_detected=True,
            failure_type="context_loss",
            severity="medium",
            confidence=0.8,
            evidence=[{"expected": "Use Python.", "actual": "Used Java.", "reason": "Context ignored."}],
        )
        texts = result.evidence_texts()
        assert len(texts) == 1
        assert "Use Python" in texts[0]


class TestEvaluationResult:
    def test_valid_result(self, evaluation_result: EvaluationResult) -> None:
        assert evaluation_result.status.value == "pass"
        assert evaluation_result.overall_score == 84.05
        assert evaluation_result.created_at is not None

    def test_auto_defaults(self) -> None:
        result = EvaluationResult(
            evaluation_id="E-1",
            call_id="C-1",
            agent_version="v1",
            dimension_scores={
                "correctness": 90.0,
                "context_handling": 90.0,
                "recovery": 90.0,
                "policy_compliance": 90.0,
                "conversation_quality": 90.0,
            },
            overall_score=90.0,
            status="pass",
            confidence=0.9,
        )
        assert result.failure_detected is False
        assert result.human_review_required is False
        assert result.severity == Severity.LOW
        assert result.recommendations == []

    def test_score_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationResult(
                evaluation_id="E-1",
                call_id="C-1",
                agent_version="v1",
                dimension_scores={
                    "correctness": 90.0,
                    "context_handling": 90.0,
                    "recovery": 90.0,
                    "policy_compliance": 90.0,
                    "conversation_quality": 90.0,
                },
                overall_score=150,
                status="pass",
                confidence=0.9,
            )


class TestEvaluationTestCase:
    def test_valid_test_id(self, test_case: EvaluationTestCase) -> None:
        assert test_case.test_id == "TEST-001"

    @pytest.mark.parametrize("bad_id", ["TEST-01", "TEST-1000", "test-001", "TEST001"])
    def test_invalid_test_id_rejected(self, bad_id: str) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestCase(
                test_id=bad_id,
                name="x",
                category="SUCCESS",
                user_input="i",
                expected_behavior="b",
                expected_result="r",
                actual_response="a",
                scenario="s",
            )

    def test_range_validation(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestCase(
                test_id="TEST-001",
                name="x",
                category="SUCCESS",
                user_input="i",
                expected_behavior="b",
                expected_result="r",
                actual_response="a",
                scenario="s",
                min_score=80,
                max_score=70,
            )

    def test_to_evaluation_input(self, test_case: EvaluationTestCase) -> None:
        evaluation_input = test_case.to_evaluation_input("v1")
        assert evaluation_input.call_id == "TEST-001"
        assert evaluation_input.agent_version == "v1"
        assert evaluation_input.scenario == "success"
        assert evaluation_input.metadata["test_id"] == "TEST-001"


class TestEvaluationTestResult:
    def test_valid_result(self, test_case: EvaluationTestCase) -> None:
        result = EvaluationTestResult(
            test_id="TEST-001",
            test_name=test_case.name,
            passed=True,
            score=90.0,
            confidence=0.9,
            failure_detected=False,
            review_decision="accept",
        )
        assert result.passed is True
        assert result.mismatch_details == []

    def test_execution_time_non_negative(self) -> None:
        with pytest.raises(ValidationError):
            EvaluationTestResult(test_id="TEST-001", passed=True, execution_time_ms=-1)


class TestTestRunResult:
    def test_valid_summary(self) -> None:
        summary = TestRunResult(
            run_id="run-1",
            agent_version="v1",
            total_tests=20,
            passed_tests=18,
            failed_tests=2,
            execution_errors=0,
            pass_rate=0.9,
            average_score=82.4,
            median_score=80.0,
            min_score=20.0,
            max_score=95.0,
            average_confidence=0.81,
            min_confidence=0.4,
            failure_rate=0.35,
            review_rate=0.1,
            human_review_rate=0.05,
            re_evaluation_rate=0.05,
            escalation_rate=0.0,
            insufficient_evidence_rate=0.0,
            failure_distribution={"incorrect_answer": 2},
            severity_distribution={"low": 10},
            dimension_averages={"correctness": 80.0},
        )
        assert summary.pass_rate == 0.9
        assert summary.total_tests == 20

    def test_failure_rate_bounds_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TestRunResult(
                run_id="r",
                agent_version="v1",
                total_tests=1,
                passed_tests=0,
                failed_tests=1,
                execution_errors=0,
                pass_rate=0.0,
                average_score=10,
                median_score=10,
                min_score=10,
                max_score=10,
                average_confidence=0.1,
                min_confidence=0.1,
                failure_rate=1.5,
                review_rate=0.0,
                human_review_rate=0.0,
                re_evaluation_rate=0.0,
                escalation_rate=0.0,
                insufficient_evidence_rate=0.0,
            )


class TestHumanReviewCase:
    def test_valid_case(self) -> None:
        case = HumanReviewCase(
            case_id="HR-0001",
            evaluation_id="EVAL-0001",
            call_id="CALL-0001",
            agent_version="v1",
            reason="Low evaluator confidence",
            confidence=0.41,
            threshold=0.70,
            disagreement=True,
            expected_score=90,
            actual_score=58,
        )
        assert case.status.value == "pending"
        assert case.disagreement is True

    def test_auto_pending_status(self) -> None:
        case = HumanReviewCase(
            case_id="HR-1",
            evaluation_id="E-1",
            call_id="C-1",
            agent_version="v1",
            reason="x",
            confidence=0.5,
            threshold=0.7,
        )
        assert case.status.value == "pending"


class TestRegressionResult:
    def test_improvement(self) -> None:
        result = RegressionResult(
            baseline_version="v1",
            candidate_version="v2",
            baseline_score=72,
            candidate_score=84,
            improvement=12,
            regression_detected=False,
            unchanged_performance=False,
            dimension_deltas={name: 1.0 for name in DIMENSIONS},
        )
        assert result.improvement == 12

    def test_regression(self) -> None:
        result = RegressionResult(
            baseline_version="v1",
            candidate_version="v2",
            baseline_score=91,
            candidate_score=70,
            improvement=-21,
            regression_detected=True,
            unchanged_performance=False,
            dimension_deltas={name: -2.0 for name in DIMENSIONS},
        )
        assert result.regression_detected is True


class TestVersionResult:
    def test_valid_version_result(self) -> None:
        result = VersionResult(
            agent_version="v1",
            overall_score=72,
            dimension_scores={name: 72.0 for name in DIMENSIONS},
            failure_rate=0.2,
            confidence=0.8,
        )
        assert result.to_dimension_scores()["correctness"] == 72.0

    def test_missing_dimension_defaults_to_zero(self) -> None:
        result = VersionResult(
            agent_version="v1",
            overall_score=72,
            dimension_scores={"correctness": 72.0},
            failure_rate=0.2,
            confidence=0.8,
        )
        scores = result.to_dimension_scores()
        assert scores["correctness"] == 72.0
        assert scores["context_handling"] == 0.0


class TestDimensions:
    def test_default_weights_sum_to_one(self) -> None:
        assert abs(sum(DEFAULT_WEIGHTS.values()) - 1.0) < 1e-6

    def test_default_weights_cover_all_dimensions(self) -> None:
        assert set(DEFAULT_WEIGHTS) == set(DIMENSIONS)


class TestEnums:
    def test_failure_type_values(self) -> None:
        expected = {
            "none",
            "incorrect_answer",
            "context_loss",
            "hallucination",
            "incomplete_response",
            "recovery_failure",
            "wrong_action",
            "policy_violation",
            "inconsistent_response",
            "low_confidence",
            "judge_disagreement",
            "unknown_failure",
        }
        assert {ft.value for ft in FailureType} == expected

    def test_severity_ordering(self) -> None:
        assert Severity.LOW < Severity.MEDIUM < Severity.HIGH < Severity.CRITICAL


class TestSerialization:
    def test_roundtrip_json(self, evaluation_input: EvaluationInput) -> None:
        payload = evaluation_input.model_dump_json()
        rebuilt = EvaluationInput.model_validate_json(payload)
        assert rebuilt == evaluation_input

    def test_enums_serialize_to_stable_strings(self, failure_result: FailureResult) -> None:
        data = failure_result.model_dump(mode="json")
        assert data["failure_type"] == "hallucination"
        assert data["severity"] == "high"


class TestJudgeInput:
    def test_valid_judge_input(self) -> None:
        judge_input = JudgeInput(
            evaluation_id="E-1",
            call_id="C-1",
            user_input="hi",
            expected_behavior="greet",
            expected_result="hello",
            actual_response="hello",
        )
        assert judge_input.call_id == "C-1"
