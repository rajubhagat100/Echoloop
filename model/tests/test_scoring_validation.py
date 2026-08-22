"""Tests for the scoring validators (weights and scores)."""

from __future__ import annotations

import math

import pytest

from model.scoring import validate_scores, validate_weights
from model.scoring.errors import InvalidScoresError, InvalidWeightsError


class TestValidateWeights:
    VALID = {
        "correctness": 0.30,
        "context_handling": 0.20,
        "recovery": 0.20,
        "policy_compliance": 0.15,
        "conversation_quality": 0.15,
    }

    def test_valid(self) -> None:
        assert validate_weights(self.VALID) == self.VALID

    def test_missing_dimension(self) -> None:
        weights = dict(self.VALID)
        del weights["recovery"]
        with pytest.raises(InvalidWeightsError, match="recovery"):
            validate_weights(weights)

    def test_extra_dimension(self) -> None:
        weights = dict(self.VALID)
        weights["bonus"] = 0.0
        with pytest.raises(InvalidWeightsError, match="bonus"):
            validate_weights(weights)

    @pytest.mark.parametrize("bad", [-0.1, 1.1])
    def test_out_of_range(self, bad: float) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = bad
        with pytest.raises(InvalidWeightsError):
            validate_weights(weights)

    def test_nan(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = math.nan
        with pytest.raises(InvalidWeightsError):
            validate_weights(weights)

    def test_inf(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = math.inf
        with pytest.raises(InvalidWeightsError):
            validate_weights(weights)

    def test_bool_rejected(self) -> None:
        weights = dict(self.VALID)
        weights["correctness"] = True
        with pytest.raises(InvalidWeightsError):
            validate_weights(weights)

    def test_sum_tolerance(self) -> None:
        weights = {
            "correctness": 0.30001,
            "context_handling": 0.2,
            "recovery": 0.2,
            "policy_compliance": 0.15,
            "conversation_quality": 0.14999,
        }
        validate_weights(weights)  # within 1e-4 tolerance


class TestValidateScores:
    VALID = {
        "correctness": 82.0,
        "context_handling": 91.0,
        "recovery": 64.0,
        "policy_compliance": 95.0,
        "conversation_quality": 87.0,
    }

    def test_valid(self) -> None:
        assert validate_scores(self.VALID) == self.VALID

    def test_unknown_key(self) -> None:
        scores = dict(self.VALID)
        scores["mystery"] = 10.0
        with pytest.raises(InvalidScoresError, match="mystery"):
            validate_scores(scores)

    def test_negative(self) -> None:
        scores = dict(self.VALID)
        scores["recovery"] = -1.0
        with pytest.raises(InvalidScoresError, match="recovery"):
            validate_scores(scores)

    def test_above_100(self) -> None:
        scores = dict(self.VALID)
        scores["correctness"] = 101.0
        with pytest.raises(InvalidScoresError, match="correctness"):
            validate_scores(scores)

    def test_nan(self) -> None:
        scores = dict(self.VALID)
        scores["correctness"] = math.nan
        with pytest.raises(InvalidScoresError):
            validate_scores(scores)

    def test_inf(self) -> None:
        scores = dict(self.VALID)
        scores["correctness"] = math.inf
        with pytest.raises(InvalidScoresError):
            validate_scores(scores)

    def test_string(self) -> None:
        scores = dict(self.VALID)
        scores["correctness"] = "82"
        with pytest.raises(InvalidScoresError):
            validate_scores(scores)

    def test_none_rejected(self) -> None:
        scores = dict(self.VALID)
        scores["recovery"] = None
        with pytest.raises(InvalidScoresError):
            validate_scores(scores)

    def test_bool_rejected(self) -> None:
        scores = dict(self.VALID)
        scores["correctness"] = True
        with pytest.raises(InvalidScoresError):
            validate_scores(scores)
