"""Tests for ScoringConfig validation."""

from __future__ import annotations

import math

import pytest
from pydantic import ValidationError

from model.scoring import ScoringConfig
from model.scoring.errors import InvalidThresholdsError, InvalidWeightsError
from model.schemas import PerformanceCategory, Severity


class TestScoringConfigDefaults:
    def test_default_config_valid(self) -> None:
        cfg = ScoringConfig()
        assert abs(sum(cfg.weights.values()) - 1.0) < 1e-6
        assert cfg.pass_threshold == 70.0
        assert cfg.rounding_precision == 2

    def test_default_weights(self) -> None:
        cfg = ScoringConfig()
        assert cfg.weights["correctness"] == 0.30
        assert cfg.weights["context_handling"] == 0.20
        assert cfg.weights["recovery"] == 0.20
        assert cfg.weights["policy_compliance"] == 0.15
        assert cfg.weights["conversation_quality"] == 0.15

    def test_default_category_thresholds(self) -> None:
        cfg = ScoringConfig()
        assert cfg.category_thresholds[PerformanceCategory.EXCELLENT] == 90.0
        assert cfg.category_thresholds[PerformanceCategory.CRITICAL] == 0.0

    def test_default_severity_thresholds(self) -> None:
        cfg = ScoringConfig()
        assert cfg.severity_thresholds[Severity.NONE] == 90.0
        assert cfg.severity_thresholds[Severity.CRITICAL] == 0.0


class TestScoringConfigWeights:
    VALID = {
        "correctness": 0.40,
        "context_handling": 0.20,
        "recovery": 0.15,
        "policy_compliance": 0.15,
        "conversation_quality": 0.10,
    }

    def test_custom_weights_valid(self) -> None:
        cfg = ScoringConfig(weights=self.VALID)
        assert cfg.weights == self.VALID

    @pytest.mark.parametrize(
        "weights",
        [
            {"correctness": 0.30, "context_handling": 0.20, "recovery": 0.20, "policy_compliance": 0.15, "conversation_quality": 0.05},  # sums 0.90
            {"correctness": 0.30, "context_handling": 0.20, "recovery": 0.20, "policy_compliance": 0.15, "conversation_quality": 0.20},  # sums 1.05
        ],
    )
    def test_wrong_total_rejected(self, weights: dict[str, float]) -> None:
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_missing_dimension_rejected(self) -> None:
        weights = dict(self.VALID)
        del weights["recovery"]
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_extra_dimension_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["extra"] = 0.0
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_negative_weight_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = -0.1
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_weight_above_one_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = 1.5
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_nan_weight_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = math.nan
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_inf_weight_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = math.inf
        with pytest.raises(InvalidWeightsError):
            ScoringConfig(weights=weights)

    def test_numeric_string_weight_coerced(self) -> None:
        weights = {name: "0.2" for name in self.VALID}
        cfg = ScoringConfig(weights=weights)
        assert all(isinstance(w, float) for w in cfg.weights.values())

    def test_non_numeric_weight_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = "heavy"
        with pytest.raises((ValidationError, InvalidWeightsError)):
            ScoringConfig(weights=weights)

    def test_float_tolerance_allowed(self) -> None:
        weights = {
            "correctness": 0.3,
            "context_handling": 0.2,
            "recovery": 0.2,
            "policy_compliance": 0.1501,
            "conversation_quality": 0.1499,
        }
        ScoringConfig(weights=weights)  # sums to 1.0 within tolerance


class TestScoringConfigThresholds:
    def test_pass_threshold_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScoringConfig(pass_threshold=101)
        with pytest.raises(ValidationError):
            ScoringConfig(pass_threshold=-1)

    def test_rounding_precision_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScoringConfig(rounding_precision=-1)
        with pytest.raises(ValidationError):
            ScoringConfig(rounding_precision=7)

    def test_missing_category_rejected(self) -> None:
        thresholds = dict(ScoringConfig().category_thresholds)
        del thresholds[PerformanceCategory.POOR]
        with pytest.raises(InvalidThresholdsError):
            ScoringConfig(category_thresholds=thresholds)

    def test_unknown_category_rejected(self) -> None:
        thresholds = dict(ScoringConfig().category_thresholds)
        thresholds["superb"] = 95.0
        with pytest.raises(ValidationError):
            ScoringConfig(category_thresholds=thresholds)

    def test_non_descending_categories_rejected(self) -> None:
        thresholds = dict(ScoringConfig().category_thresholds)
        thresholds[PerformanceCategory.EXCELLENT] = 80.0  # equals GOOD bound
        with pytest.raises(InvalidThresholdsError):
            ScoringConfig(category_thresholds=thresholds)

    def test_lowest_bound_not_zero_rejected(self) -> None:
        thresholds = dict(ScoringConfig().category_thresholds)
        thresholds[PerformanceCategory.CRITICAL] = 10.0
        with pytest.raises(InvalidThresholdsError):
            ScoringConfig(category_thresholds=thresholds)

    def test_missing_severity_rejected(self) -> None:
        thresholds = dict(ScoringConfig().severity_thresholds)
        del thresholds[Severity.HIGH]
        with pytest.raises(InvalidThresholdsError):
            ScoringConfig(severity_thresholds=thresholds)
