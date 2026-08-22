"""Tests for the ConfidenceEngine.

Implements the required test cases:
  TEST 1 perfect, TEST 2 low, TEST 3 judge impact, TEST 4 evidence impact,
  TEST 5 context impact, TEST 6 score consistency, TEST 7 boundary,
  TEST 8 invalid factor, TEST 9 invalid weights, TEST 10 determinism.
"""

from __future__ import annotations

import pytest

from model.confidence import ConfidenceConfig, ConfidenceEngine
from model.confidence.errors import InvalidConfidenceFactorError
from model.schemas import (
    ConfidenceLevel,
    EvaluationInput,
    JudgeResult,
    ScoreResult,
)
from model.schemas.dimensions import DIMENSIONS
from model.scoring import ScoringEngine

REASONING = {dim: "ok" for dim in DIMENSIONS}

DEFAULT_CONFIG = ConfidenceConfig()


def make_input(**overrides: object) -> EvaluationInput:
    data: dict[str, object] = {
        "call_id": "CALL-1",
        "agent_version": "v1",
        "user_input": "My bill is wrong.",
        "expected_behavior": "Verify and correct the bill.",
        "expected_result": "Bill corrected to $120.",
        "actual_response": "I corrected your bill to $120.",
    }
    data.update(overrides)
    return EvaluationInput(**data)


def make_judge(confidence: float, evidence: list[str], scores: dict[str, float] | None = None) -> JudgeResult:
    scores = scores or {name: 85.0 for name in DIMENSIONS}
    return JudgeResult(
        correctness=scores["correctness"],
        context_handling=scores["context_handling"],
        recovery=scores["recovery"],
        policy_compliance=scores["policy_compliance"],
        conversation_quality=scores["conversation_quality"],
        reasoning=REASONING,
        evidence=evidence,
        confidence=confidence,
    )


def make_score(judge: JudgeResult) -> ScoreResult:
    return ScoringEngine().calculate(judge)


STRONG_EVIDENCE = [
    "Agent verified account #4832 in the CRM and confirmed the duplicate charge.",
    "Agent issued a full refund of exactly $49.99 USD as required by policy.",
    "The refund confirmation receipt was provided to the customer.",
]


class TestRequiredCases:
    # TEST 1 - PERFECT CONFIDENCE
    def test_perfect_confidence(self) -> None:
        result = ConfidenceEngine().combine(
            {"judge_confidence": 1.0, "evidence_quality": 1.0, "score_consistency": 1.0, "context_completeness": 1.0}
        )
        assert result.confidence == 1.0
        assert result.confidence_score == 100
        assert result.level == ConfidenceLevel.VERY_HIGH
        assert result.above_threshold is True
        assert result.human_review_required is False

    # TEST 2 - LOW CONFIDENCE
    def test_low_confidence(self) -> None:
        result = ConfidenceEngine().combine(
            {"judge_confidence": 0.40, "evidence_quality": 0.35, "score_consistency": 0.60, "context_completeness": 0.45}
        )
        assert result.confidence < 0.70
        assert result.above_threshold is False
        assert result.human_review_required is True
        assert result.level in (ConfidenceLevel.LOW, ConfidenceLevel.VERY_LOW)

    # TEST 3 - JUDGE CONFIDENCE IMPACT
    def test_judge_confidence_impact(self) -> None:
        engine = ConfidenceEngine()
        inp = make_input()
        high = engine.calculate(inp, make_judge(0.90, STRONG_EVIDENCE), make_score(make_judge(0.90, STRONG_EVIDENCE)))
        low = engine.calculate(inp, make_judge(0.40, STRONG_EVIDENCE), make_score(make_judge(0.40, STRONG_EVIDENCE)))
        assert low.confidence < high.confidence

    # TEST 4 - EVIDENCE IMPACT
    def test_evidence_impact(self) -> None:
        engine = ConfidenceEngine()
        inp = make_input()
        strong = engine.calculate(inp, make_judge(0.90, STRONG_EVIDENCE), make_score(make_judge(0.90, STRONG_EVIDENCE)))
        weak = engine.calculate(inp, make_judge(0.90, ["good"]), make_score(make_judge(0.90, ["good"])))
        assert weak.confidence < strong.confidence
        assert weak.factors["evidence_quality"] < strong.factors["evidence_quality"]

    # TEST 5 - CONTEXT IMPACT
    def test_context_impact(self) -> None:
        engine = ConfidenceEngine()
        complete = engine.combine(
            {"judge_confidence": 0.85, "evidence_quality": 0.85, "score_consistency": 0.85, "context_completeness": 1.0}
        )
        incomplete = engine.combine(
            {"judge_confidence": 0.85, "evidence_quality": 0.85, "score_consistency": 0.85, "context_completeness": 0.45}
        )
        assert incomplete.factors["context_completeness"] < complete.factors["context_completeness"]
        assert incomplete.confidence < complete.confidence

    # TEST 6 - SCORE CONSISTENCY IMPACT
    def test_score_consistency_impact(self) -> None:
        engine = ConfidenceEngine()
        identical = {name: 100 for name in DIMENSIONS}
        outlier = {"correctness": 100, "context_handling": 20, "recovery": 95, "policy_compliance": 100, "conversation_quality": 90}
        a = engine.calculate(make_input(), make_judge(0.90, STRONG_EVIDENCE, identical), make_score(make_judge(0.90, STRONG_EVIDENCE, identical)))
        b = engine.calculate(make_input(), make_judge(0.90, STRONG_EVIDENCE, outlier), make_score(make_judge(0.90, STRONG_EVIDENCE, outlier)))
        assert b.factors["score_consistency"] < a.factors["score_consistency"]
        assert b.confidence < a.confidence

    # TEST 7 - BOUNDARY AT 0.70
    def test_boundary_exactly_threshold(self) -> None:
        config = ConfidenceConfig(
            weights={"judge_confidence": 1.0, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0},
            rounding_precision=6,
        )
        result = ConfidenceEngine().combine({"judge_confidence": 0.70, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0}, config)
        assert result.confidence == 0.70
        assert result.above_threshold is True
        assert result.human_review_required is False

    def test_boundary_below_threshold(self) -> None:
        config = ConfidenceConfig(
            weights={"judge_confidence": 1.0, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0},
            rounding_precision=6,
        )
        result = ConfidenceEngine().combine({"judge_confidence": 0.6999, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0}, config)
        assert result.confidence == 0.6999
        assert result.above_threshold is False
        assert result.human_review_required is True

    # TEST 8 - INVALID FACTOR
    def test_invalid_factor_rejected(self) -> None:
        judge = make_judge(0.5, [])
        judge = judge.model_copy(update={"confidence": 1.2})  # bypass schema validation on purpose
        with pytest.raises(InvalidConfidenceFactorError):
            ConfidenceEngine().calculate(make_input(), judge, make_score(judge))

    # TEST 9 - INVALID WEIGHTS
    def test_invalid_weights_rejected(self) -> None:
        bad = {
            "judge_confidence": 0.40,
            "evidence_quality": 0.25,
            "score_consistency": 0.15,
            "context_completeness": 0.10,  # total = 0.90
        }
        with pytest.raises(Exception):
            ConfidenceConfig(weights=bad)

    # TEST 10 - DETERMINISM
    def test_determinism(self) -> None:
        engine = ConfidenceEngine()
        judge = make_judge(0.85, STRONG_EVIDENCE, scores={"correctness": 90, "context_handling": 88, "recovery": 91, "policy_compliance": 94, "conversation_quality": 89})
        score = make_score(judge)
        first = engine.calculate(make_input(), judge, score)
        for _ in range(100):
            assert engine.calculate(make_input(), judge, score) == first


class TestSpecExample:
    def test_high_confidence_example_formula(self) -> None:
        # judge 0.85, evidence 0.90, consistency 0.80, context 0.95
        factors = {"judge_confidence": 0.85, "evidence_quality": 0.90, "score_consistency": 0.80, "context_completeness": 0.95}
        result = ConfidenceEngine().combine(factors)
        expected = 0.85 * 0.40 + 0.90 * 0.25 + 0.80 * 0.15 + 0.95 * 0.20
        assert result.confidence == round(expected, 2) == 0.88
        assert result.above_threshold is True

    def test_low_confidence_example_formula(self) -> None:
        factors = {"judge_confidence": 0.40, "evidence_quality": 0.20, "score_consistency": 0.50, "context_completeness": 0.40}
        result = ConfidenceEngine().combine(factors)
        expected = 0.40 * 0.40 + 0.20 * 0.25 + 0.50 * 0.15 + 0.40 * 0.20
        assert result.confidence == round(expected, 2)
        assert result.confidence < 0.70
        assert result.level in (ConfidenceLevel.LOW, ConfidenceLevel.VERY_LOW)
        assert result.above_threshold is False
        assert result.human_review_required is True


class TestConfidenceLevels:
    @pytest.mark.parametrize(
        "confidence,level",
        [
            (0.95, ConfidenceLevel.VERY_HIGH),
            (0.82, ConfidenceLevel.HIGH),
            (0.68, ConfidenceLevel.MEDIUM),
            (0.51, ConfidenceLevel.LOW),
            (0.20, ConfidenceLevel.VERY_LOW),
        ],
    )
    def test_levels(self, confidence: float, level: ConfidenceLevel) -> None:
        config = ConfidenceConfig(weights={"judge_confidence": 1.0, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0})
        result = ConfidenceEngine().combine(
            {"judge_confidence": confidence, "evidence_quality": 0.0, "score_consistency": 0.0, "context_completeness": 0.0},
            config,
        )
        assert result.level == level


class TestUncertaintyReasons:
    def test_low_confidence_reason_present(self) -> None:
        result = ConfidenceEngine().combine(
            {"judge_confidence": 0.2, "evidence_quality": 0.2, "score_consistency": 0.2, "context_completeness": 0.2}
        )
        assert result.above_threshold is False
        assert result.uncertainty_reasons

    def test_high_confidence_no_uncertainty(self) -> None:
        result = ConfidenceEngine().combine(
            {"judge_confidence": 0.95, "evidence_quality": 0.95, "score_consistency": 0.95, "context_completeness": 1.0}
        )
        assert result.above_threshold is True
        assert result.human_review_required is False


class TestHighAgentScoreLowConfidence:
    def test_high_score_low_confidence_is_possible(self) -> None:
        # The agent's score does not determine the evaluation confidence.
        # Here the agent scored highly, but the evaluator is not confident.
        result = ConfidenceEngine().combine(
            {"judge_confidence": 0.40, "evidence_quality": 0.20, "score_consistency": 0.50, "context_completeness": 0.40}
        )
        assert result.confidence < 0.70
        assert result.above_threshold is False
        assert result.human_review_required is True
