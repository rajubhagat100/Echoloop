"""Tests for deterministic failure-severity calculation."""

from __future__ import annotations

import pytest

from model.failure_detection import FailureDetectionConfig, calculate_failure_severity
from model.schemas import FailureType, Severity

CONFIG = FailureDetectionConfig()


class TestBaseSeverity:
    @pytest.mark.parametrize(
        "failure_type,expected",
        [
            (FailureType.POLICY_VIOLATION, Severity.HIGH),
            (FailureType.WRONG_ACTION, Severity.HIGH),
            (FailureType.HALLUCINATION, Severity.HIGH),
            (FailureType.CONTEXT_LOSS, Severity.MEDIUM),
            (FailureType.RECOVERY_FAILURE, Severity.MEDIUM),
            (FailureType.INCOMPLETE_RESPONSE, Severity.MEDIUM),
            (FailureType.INCONSISTENT_RESPONSE, Severity.MEDIUM),
            (FailureType.INCORRECT_ANSWER, Severity.MEDIUM),
            (FailureType.JUDGE_DISAGREEMENT, Severity.MEDIUM),
            (FailureType.LOW_CONFIDENCE, Severity.LOW),
            (FailureType.UNKNOWN_FAILURE, Severity.HIGH),
        ],
    )
    def test_base_severity(self, failure_type: FailureType, expected: Severity) -> None:
        result = calculate_failure_severity(
            failure_type,
            source_score=60.0,
            base_severity=CONFIG.failure_severity[failure_type],
            escalation_score=CONFIG.severity_escalation_score,
        )
        assert result == expected


class TestEscalation:
    @pytest.mark.parametrize(
        "failure_type,low_score,expected",
        [
            (FailureType.INCORRECT_ANSWER, 20.0, Severity.HIGH),   # MEDIUM -> HIGH
            (FailureType.POLICY_VIOLATION, 10.0, Severity.CRITICAL),  # HIGH -> CRITICAL
            (FailureType.CONTEXT_LOSS, 15.0, Severity.HIGH),       # MEDIUM -> HIGH
            (FailureType.LOW_CONFIDENCE, 0.0, Severity.MEDIUM),    # LOW -> MEDIUM
        ],
    )
    def test_escalation_when_source_score_low(self, failure_type: FailureType, low_score: float, expected: Severity) -> None:
        result = calculate_failure_severity(
            failure_type,
            source_score=low_score,
            base_severity=CONFIG.failure_severity[failure_type],
            escalation_score=CONFIG.severity_escalation_score,
        )
        assert result == expected

    def test_no_escalation_at_threshold(self) -> None:
        result = calculate_failure_severity(
            FailureType.INCORRECT_ANSWER,
            source_score=30.0,
            base_severity=Severity.MEDIUM,
            escalation_score=30.0,
        )
        assert result == Severity.MEDIUM

    def test_no_source_score_no_escalation(self) -> None:
        result = calculate_failure_severity(
            FailureType.UNKNOWN_FAILURE,
            source_score=None,
            base_severity=Severity.HIGH,
            escalation_score=30.0,
        )
        assert result == Severity.HIGH

    def test_never_above_critical(self) -> None:
        result = calculate_failure_severity(
            FailureType.POLICY_VIOLATION,
            source_score=0.0,
            base_severity=Severity.CRITICAL,
            escalation_score=30.0,
        )
        assert result == Severity.CRITICAL

    def test_never_none_for_detected(self) -> None:
        result = calculate_failure_severity(
            FailureType.LOW_CONFIDENCE,
            source_score=60.0,
            base_severity=Severity.NONE,
            escalation_score=30.0,
        )
        assert result == Severity.LOW

    def test_severity_ordering_semantic(self) -> None:
        low = calculate_failure_severity(FailureType.LOW_CONFIDENCE, None, Severity.LOW, escalation_score=30.0)
        high = calculate_failure_severity(FailureType.POLICY_VIOLATION, None, Severity.HIGH, escalation_score=30.0)
        assert low < high


class TestConfigSeverityCoverage:
    def test_config_covers_all_detectables(self) -> None:
        from model.failure_detection.config import DETECTABLE_FAILURES

        assert set(CONFIG.failure_severity) == set(DETECTABLE_FAILURES)
        assert set(CONFIG.recommended_actions) == set(DETECTABLE_FAILURES)
