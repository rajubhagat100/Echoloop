"""Tests for review-priority resolution."""

from __future__ import annotations

import pytest

from model.review import HandleBeingWrongConfig, resolve_review_priority
from model.schemas import ReviewPriority, ReviewTrigger


class TestResolveReviewPriority:
    def test_highest_wins(self) -> None:
        config = HandleBeingWrongConfig()
        triggers = [ReviewTrigger.LOW_EVALUATION_CONFIDENCE, ReviewTrigger.HIGH_IMPACT_FAILURE]
        assert resolve_review_priority(triggers, 0.9, config) == ReviewPriority.CRITICAL

    def test_low_confidence_medium(self) -> None:
        config = HandleBeingWrongConfig()
        assert resolve_review_priority([ReviewTrigger.LOW_EVALUATION_CONFIDENCE], 0.6, config) == ReviewPriority.MEDIUM

    def test_low_confidence_escalates_when_very_low(self) -> None:
        config = HandleBeingWrongConfig()
        assert resolve_review_priority([ReviewTrigger.LOW_EVALUATION_CONFIDENCE], 0.2, config) == ReviewPriority.HIGH

    def test_anomaly_low(self) -> None:
        config = HandleBeingWrongConfig()
        assert resolve_review_priority([ReviewTrigger.JUDGE_SCORE_ANOMALY], 0.9, config) == ReviewPriority.LOW

    def test_empty_triggers_defaults_low(self) -> None:
        config = HandleBeingWrongConfig()
        assert resolve_review_priority([], 0.9, config) == ReviewPriority.LOW

    def test_priority_ordering_semantic(self) -> None:
        assert ReviewPriority.LOW < ReviewPriority.MEDIUM < ReviewPriority.HIGH < ReviewPriority.CRITICAL


class TestConfigValidation:
    def test_trigger_priority_covers_all(self) -> None:
        from model.review.config import ALL_TRIGGERS

        bad = list(ALL_TRIGGERS)[:-1]
        with pytest.raises(ValueError):
            HandleBeingWrongConfig(trigger_priority=bad)

    def test_trigger_priority_no_duplicates(self) -> None:
        from model.review.config import ALL_TRIGGERS

        dup = list(ALL_TRIGGERS) + [ALL_TRIGGERS[0]]
        with pytest.raises(ValueError):
            HandleBeingWrongConfig(trigger_priority=dup)

    def test_min_multiple_failures_bound(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            HandleBeingWrongConfig(min_multiple_failures=1)

    def test_high_impact_severity_configurable(self) -> None:
        config = HandleBeingWrongConfig(high_impact_severity="high")
        assert config.high_impact_severity.value == "high"
