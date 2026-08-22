"""Tests for the deterministic ScoringEngine.

Implements the required test cases:
  TEST 1 perfect, TEST 2 zero, TEST 3 normal, TEST 4 pass boundary,
  TEST 5 fail boundary, TEST 6 invalid score, TEST 7 negative score,
  TEST 8 invalid weights, TEST 9 custom weights, TEST 10 determinism.
"""

from __future__ import annotations

import math

import pytest

from model.scoring import ScoringConfig, ScoringEngine
from model.scoring.errors import InvalidScoresError, InvalidWeightsError
from model.schemas import EvaluationStatus, PerformanceCategory, Severity
from model.schemas.dimensions import DIMENSIONS
from model.schemas.judge import JudgeResult

REASONING = {dim: "ok" for dim in DIMENSIONS}


def judge_result(scores: dict[str, float], recovery_applicable: bool = True) -> JudgeResult:
    recovery = scores.get("recovery")
    return JudgeResult(
        correctness=scores["correctness"],
        context_handling=scores["context_handling"],
        recovery=recovery if recovery_applicable else None,
        policy_compliance=scores["policy_compliance"],
        conversation_quality=scores["conversation_quality"],
        reasoning=REASONING,
        evidence=[],
        confidence=0.9,
        recovery_applicable=recovery_applicable,
    )


def flat(scores: dict[str, float]) -> dict[str, float]:
    return {name: scores.get(name, 0.0) for name in DIMENSIONS}


DEFAULT = {"correctness": 0.30, "context_handling": 0.20, "recovery": 0.20, "policy_compliance": 0.15, "conversation_quality": 0.15}


class TestRequiredCases:
    # TEST 1 - PERFECT SCORE
    def test_perfect_score(self) -> None:
        result = ScoringEngine().calculate(judge_result(flat({name: 100 for name in DIMENSIONS})))
        assert result.overall_score == 100.0
        assert result.status == EvaluationStatus.PASS
        assert result.performance_category == PerformanceCategory.EXCELLENT
        assert result.severity == Severity.NONE

    # TEST 2 - ZERO SCORE
    def test_zero_score(self) -> None:
        result = ScoringEngine().calculate(judge_result(flat({name: 0 for name in DIMENSIONS})))
        assert result.overall_score == 0.0
        assert result.status == EvaluationStatus.FAIL
        assert result.performance_category == PerformanceCategory.CRITICAL
        assert result.severity == Severity.CRITICAL

    # TEST 3 - NORMAL SCORE (manual verification of arithmetic)
    def test_normal_score_arithmetic(self) -> None:
        scores = {
            "correctness": 82,
            "context_handling": 91,
            "recovery": 64,
            "policy_compliance": 95,
            "conversation_quality": 87,
        }
        result = ScoringEngine().calculate(judge_result(flat(scores)))

        assert result.weighted_contributions == {
            "correctness": 24.6,
            "context_handling": 18.2,
            "recovery": 12.8,
            "policy_compliance": 14.25,
            "conversation_quality": 13.05,
        }
        expected = 82 * 0.30 + 91 * 0.20 + 64 * 0.20 + 95 * 0.15 + 87 * 0.15
        assert result.overall_score == round(expected, 2) == 82.9
        assert result.status == EvaluationStatus.PASS
        assert result.performance_category == PerformanceCategory.GOOD
        assert result.severity == Severity.LOW

    def test_normal_score_breakdown(self) -> None:
        result = ScoringEngine().calculate(judge_result(flat({"correctness": 82})))
        c = result.dimension_contributions["correctness"]
        assert c.raw_score == 82.0
        assert c.weight == 0.30
        assert c.contribution == 24.6

    # TEST 4 - PASS BOUNDARY (exactly 70)
    def test_pass_boundary(self) -> None:
        result = ScoringEngine().calculate(judge_result(flat({name: 70 for name in DIMENSIONS})))
        assert result.overall_score == 70.0
        assert result.status == EvaluationStatus.PASS

    # TEST 5 - FAIL BOUNDARY (just below 70)
    def test_fail_boundary(self) -> None:
        result = ScoringEngine().calculate(judge_result(flat({name: 69.99 for name in DIMENSIONS})))
        assert result.overall_score == 69.99
        assert result.overall_score < 70.0
        assert result.status == EvaluationStatus.FAIL

    # TEST 6 - INVALID SCORE
    def test_invalid_score_rejected(self) -> None:
        with pytest.raises(InvalidScoresError):
            ScoringEngine().calculate_scores({**flat({}), "correctness": 101})

    # TEST 7 - NEGATIVE SCORE
    def test_negative_score_rejected(self) -> None:
        with pytest.raises(InvalidScoresError):
            ScoringEngine().calculate_scores({**flat({}), "recovery": -1})

    # TEST 8 - INVALID WEIGHTS
    def test_invalid_weights_rejected(self) -> None:
        bad_weights = dict(DEFAULT)
        bad_weights["conversation_quality"] = 0.05  # total = 0.90
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=bad_weights)

    # TEST 9 - CUSTOM WEIGHTS
    def test_custom_weights(self) -> None:
        custom = {
            "correctness": 0.40,
            "context_handling": 0.20,
            "recovery": 0.15,
            "policy_compliance": 0.15,
            "conversation_quality": 0.10,
        }
        config = ScoringConfig(weights=custom)
        result = ScoringEngine().calculate(
            judge_result(flat({"correctness": 82, "context_handling": 91, "recovery": 64, "policy_compliance": 95, "conversation_quality": 87})),
            config,
        )
        expected = 82 * 0.40 + 91 * 0.20 + 64 * 0.15 + 95 * 0.15 + 87 * 0.10
        assert result.overall_score == round(expected, 2)
        assert result.weights == custom

    # TEST 10 - DETERMINISM
    def test_determinism(self) -> None:
        engine = ScoringEngine()
        inp = judge_result(flat({"correctness": 82, "context_handling": 91, "recovery": 64, "policy_compliance": 95, "conversation_quality": 87}))
        first = engine.calculate(inp)
        for _ in range(100):
            assert engine.calculate(inp) == first


class TestPerformanceCategoryBoundaries:
    def _score(self, value: float) -> float:
        return ScoringEngine().calculate_scores(flat({name: value for name in DIMENSIONS})).overall_score

    @pytest.mark.parametrize(
        "value,category",
        [
            (90, PerformanceCategory.EXCELLENT),
            (89.9, PerformanceCategory.GOOD),
            (80, PerformanceCategory.GOOD),
            (79.9, PerformanceCategory.ACCEPTABLE),
            (70, PerformanceCategory.ACCEPTABLE),
            (69.9, PerformanceCategory.POOR),
            (50, PerformanceCategory.POOR),
            (49.9, PerformanceCategory.CRITICAL),
        ],
    )
    def test_category_boundaries(self, value: float, category: PerformanceCategory) -> None:
        result = ScoringEngine().calculate_scores(flat({name: value for name in DIMENSIONS}))
        assert result.performance_category == category


class TestSeverityBoundaries:
    @pytest.mark.parametrize(
        "value,severity",
        [
            (90, Severity.NONE),
            (89.9, Severity.LOW),
            (80, Severity.LOW),
            (79.9, Severity.MEDIUM),
            (70, Severity.MEDIUM),
            (69.9, Severity.HIGH),
            (50, Severity.HIGH),
            (49.9, Severity.CRITICAL),
        ],
    )
    def test_severity_boundaries(self, value: float, severity: Severity) -> None:
        result = ScoringEngine().calculate_scores(flat({name: value for name in DIMENSIONS}))
        assert result.severity == severity


class TestRounding:
    def test_rounds_to_two_decimals(self) -> None:
        result = ScoringEngine().calculate_scores(flat({name: 82.45678 for name in DIMENSIONS}))
        assert result.overall_score == 82.46

    def test_zero_precision(self) -> None:
        config = ScoringConfig(rounding_precision=0)
        result = ScoringEngine().calculate_scores(flat({name: 82.45678 for name in DIMENSIONS}), config)
        assert result.overall_score == 82.0

    def test_internal_precision_preserved(self) -> None:
        scores = {
            "correctness": 44.444444,
            "context_handling": 33.333333,
            "recovery": 22.222222,
            "policy_compliance": 66.666666,
            "conversation_quality": 55.555555,
        }
        expected_precise = sum(scores[name] * DEFAULT[name] for name in DIMENSIONS)
        result = ScoringEngine().calculate_scores(scores)
        assert result.overall_score == round(expected_precise, 2)


class TestMissingAndExtraKeys:
    def test_missing_dimension_rejected(self) -> None:
        scores = flat({name: 80 for name in DIMENSIONS})
        del scores["recovery"]
        with pytest.raises(InvalidScoresError, match="recovery"):
            ScoringEngine().calculate_scores(scores)

    def test_extra_dimension_rejected(self) -> None:
        scores = flat({name: 80 for name in DIMENSIONS})
        scores["extra"] = 10.0
        with pytest.raises(InvalidScoresError, match="extra"):
            ScoringEngine().calculate_scores(scores)

    def test_none_for_non_recovery_rejected(self) -> None:
        scores = flat({name: 80 for name in DIMENSIONS})
        scores["correctness"] = None
        with pytest.raises(InvalidScoresError, match="correctness"):
            ScoringEngine().calculate_scores(scores)


class TestRecoveryNotApplicable:
    def test_recovery_excluded_and_renormalized(self) -> None:
        scores = {name: 90 for name in DIMENSIONS}
        result = ScoringEngine().calculate(judge_result(flat(scores), recovery_applicable=False))
        assert "recovery" not in result.dimension_scores
        assert set(result.weights) == set(DIMENSIONS) - {"recovery"}
        assert abs(sum(result.weights.values()) - 1.0) < 1e-6
        # With 4 dims at 90 and renormalized weights (0.375/0.25/0.1875/0.1875),
        # the overall stays 90.
        assert result.overall_score == 90.0

    def test_recovery_applicable_keeps_score(self) -> None:
        scores = {name: 90 for name in DIMENSIONS}
        result = ScoringEngine().calculate(judge_result(flat(scores), recovery_applicable=True))
        assert "recovery" in result.dimension_scores


class TestStatelessness:
    def test_engine_is_stateless(self) -> None:
        engine = ScoringEngine()
        a = engine.calculate(judge_result(flat({name: 60 for name in DIMENSIONS})))
        b = engine.calculate(judge_result(flat({name: 95 for name in DIMENSIONS})))
        assert a.overall_score == 60.0
        assert b.overall_score == 95.0
        assert engine.calculate(judge_result(flat({name: 60 for name in DIMENSIONS}))) == a


class TestNaNInf:
    @pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
    def test_non_finite_scores_rejected(self, value: float) -> None:
        scores = flat({name: 80 for name in DIMENSIONS})
        scores["correctness"] = value
        with pytest.raises(InvalidScoresError):
            ScoringEngine().calculate_scores(scores)
