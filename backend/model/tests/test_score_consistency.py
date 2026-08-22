"""Tests for the deterministic score-consistency calculator."""

from __future__ import annotations

import pytest

from model.confidence import calculate_score_consistency
from model.schemas.dimensions import DIMENSIONS


def dims(values: dict[str, float]) -> dict[str, float]:
    return {name: values.get(name, 80.0) for name in DIMENSIONS}


class TestScoreConsistency:
    def test_identical_scores(self) -> None:
        assert calculate_score_consistency(dims({"correctness": 100, "context_handling": 100, "recovery": 100, "policy_compliance": 100, "conversation_quality": 100})) == 1.0

    def test_all_zero_scores(self) -> None:
        assert calculate_score_consistency(dims({name: 0 for name in DIMENSIONS})) == 1.0

    def test_close_scores_high_consistency(self) -> None:
        result = calculate_score_consistency(dims({"correctness": 90, "context_handling": 88, "recovery": 91, "policy_compliance": 94, "conversation_quality": 89}))
        assert result >= 0.90

    def test_outlier_lowers_consistency(self) -> None:
        identical = dims({"correctness": 100, "context_handling": 100, "recovery": 100, "policy_compliance": 100, "conversation_quality": 100})
        outlier = dims({"correctness": 100, "context_handling": 20, "recovery": 95, "policy_compliance": 100, "conversation_quality": 90})
        assert calculate_score_consistency(outlier) < calculate_score_consistency(identical)

    def test_large_variation_low_consistency(self) -> None:
        result = calculate_score_consistency(dims({"correctness": 0, "context_handling": 100, "recovery": 0, "policy_compliance": 100, "conversation_quality": 0}))
        assert result < 0.5

    def test_specified_case(self) -> None:
        identical = calculate_score_consistency(dims({name: 100 for name in DIMENSIONS}))
        varied = calculate_score_consistency(dims({"correctness": 100, "context_handling": 20, "recovery": 95, "policy_compliance": 100, "conversation_quality": 90}))
        assert varied < identical

    def test_returns_between_zero_and_one(self) -> None:
        for values in [
            {name: v for name, v in zip(DIMENSIONS, [100, 20, 95, 100, 90])},
            {name: v for name, v in zip(DIMENSIONS, [50, 60, 70, 80, 90])},
        ]:
            result = calculate_score_consistency(values)
            assert 0.0 <= result <= 1.0

    def test_missing_dimensions_ignored(self) -> None:
        partial = {"correctness": 80, "context_handling": 80}
        result = calculate_score_consistency(partial)
        assert result == 1.0

    def test_recovery_none_ignored(self) -> None:
        values = {name: 90.0 for name in DIMENSIONS}
        values["recovery"] = None
        assert calculate_score_consistency(values) == 1.0
