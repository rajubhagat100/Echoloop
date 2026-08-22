"""Tests for ConfidenceConfig validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.confidence import ConfidenceConfig
from model.confidence.errors import InvalidConfidenceWeightsError
from model.scoring.errors import InvalidThresholdsError
from model.schemas import ConfidenceLevel


class TestConfidenceConfigDefaults:
    def test_default_config_valid(self) -> None:
        cfg = ConfidenceConfig()
        assert abs(sum(cfg.weights.values()) - 1.0) < 1e-6
        assert cfg.weights["judge_confidence"] == 0.40
        assert cfg.weights["evidence_quality"] == 0.25
        assert cfg.weights["score_consistency"] == 0.15
        assert cfg.weights["context_completeness"] == 0.20
        assert cfg.confidence_threshold == 0.70

    def test_default_level_thresholds(self) -> None:
        cfg = ConfidenceConfig()
        assert cfg.level_thresholds[ConfidenceLevel.VERY_HIGH] == 0.90
        assert cfg.level_thresholds[ConfidenceLevel.HIGH] == 0.75
        assert cfg.level_thresholds[ConfidenceLevel.MEDIUM] == 0.60
        assert cfg.level_thresholds[ConfidenceLevel.LOW] == 0.40
        assert cfg.level_thresholds[ConfidenceLevel.VERY_LOW] == 0.0


class TestConfidenceConfigWeights:
    VALID = {
        "judge_confidence": 0.40,
        "evidence_quality": 0.25,
        "score_consistency": 0.15,
        "context_completeness": 0.20,
    }

    def test_custom_weights_valid(self) -> None:
        weights = {
            "judge_confidence": 0.50,
            "evidence_quality": 0.20,
            "score_consistency": 0.10,
            "context_completeness": 0.20,
        }
        assert ConfidenceConfig(weights=weights).weights == weights

    @pytest.mark.parametrize(
        "weights",
        [
            {"judge_confidence": 0.40, "evidence_quality": 0.25, "score_consistency": 0.15, "context_completeness": 0.10},  # 0.90
            {"judge_confidence": 0.40, "evidence_quality": 0.25, "score_consistency": 0.15, "context_completeness": 0.30},  # 1.10
        ],
    )
    def test_wrong_total_rejected(self, weights: dict[str, float]) -> None:
        with pytest.raises(InvalidConfidenceWeightsError):
            ConfidenceConfig(weights=weights)

    def test_missing_factor_rejected(self) -> None:
        weights = dict(self.VALID)
        del weights["evidence_quality"]
        with pytest.raises(InvalidConfidenceWeightsError, match="evidence_quality"):
            ConfidenceConfig(weights=weights)

    def test_extra_factor_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["bonus"] = 0.0
        with pytest.raises(InvalidConfidenceWeightsError, match="bonus"):
            ConfidenceConfig(weights=weights)

    def test_negative_weight_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["judge_confidence"] = -0.1
        with pytest.raises(InvalidConfidenceWeightsError):
            ConfidenceConfig(weights=weights)

    def test_weight_above_one_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["judge_confidence"] = 1.5
        with pytest.raises(InvalidConfidenceWeightsError):
            ConfidenceConfig(weights=weights)


class TestConfidenceConfigThresholds:
    def test_threshold_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConfidenceConfig(confidence_threshold=1.1)
        with pytest.raises(ValidationError):
            ConfidenceConfig(confidence_threshold=-0.1)

    def test_rounding_precision_out_of_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ConfidenceConfig(rounding_precision=7)

    def test_missing_level_rejected(self) -> None:
        thresholds = dict(ConfidenceConfig().level_thresholds)
        del thresholds[ConfidenceLevel.MEDIUM]
        with pytest.raises(InvalidThresholdsError):
            ConfidenceConfig(level_thresholds=thresholds)

    def test_non_descending_levels_rejected(self) -> None:
        thresholds = dict(ConfidenceConfig().level_thresholds)
        thresholds[ConfidenceLevel.VERY_HIGH] = 0.75  # equals HIGH bound
        with pytest.raises(InvalidThresholdsError):
            ConfidenceConfig(level_thresholds=thresholds)
