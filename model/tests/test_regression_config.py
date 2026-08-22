"""Tests for Module 8 regression configuration and version metadata."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.regression.config import RegressionConfig
from model.schemas import AgentVersion, FailureType, Severity


class TestRegressionConfig:
    def test_defaults(self) -> None:
        config = RegressionConfig()
        assert config.score_regression_threshold == 2.0
        assert config.pass_rate_regression_threshold == 0.05
        assert config.confidence_regression_threshold == 0.05
        assert config.dimension_change_tolerance == 0.5
        assert config.dimension_regression_threshold == 2.0
        assert config.improvement_threshold == 2.0

    def test_critical_defaults(self) -> None:
        config = RegressionConfig()
        assert FailureType.POLICY_VIOLATION in config.critical_failure_types
        assert Severity.CRITICAL in config.critical_severities

    def test_custom_thresholds(self) -> None:
        config = RegressionConfig(score_regression_threshold=5.0, confidence_regression_threshold=0.2)
        assert config.score_regression_threshold == 5.0
        assert config.confidence_regression_threshold == 0.2

    def test_invalid_threshold_rejected(self) -> None:
        with pytest.raises(ValidationError):
            RegressionConfig(pass_rate_regression_threshold=1.5)


class TestAgentVersion:
    def test_version_required(self) -> None:
        with pytest.raises(ValidationError):
            AgentVersion(version="")

    def test_version_metadata(self) -> None:
        version = AgentVersion(
            version="v2",
            commit_hash="abc123",
            build_id="build-002",
            model_name="agent-model",
            model_provider="provider",
            metadata={"stage": "candidate"},
        )
        assert version.version == "v2"
        assert version.metadata["stage"] == "candidate"
