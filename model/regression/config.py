"""Configurable thresholds for Module 8 regression evaluation."""

from __future__ import annotations

from pydantic import BaseModel, Field

from model.schemas import FailureType, Severity


class RegressionConfig(BaseModel):
    """Thresholds used by the regression engine; no values are hard-coded in risk logic."""

    score_regression_threshold: float = Field(default=2.0, ge=0.0)
    pass_rate_regression_threshold: float = Field(default=0.05, ge=0.0, le=1.0)
    failure_rate_regression_threshold: float = Field(default=0.05, ge=0.0, le=1.0)
    confidence_regression_threshold: float = Field(default=0.05, ge=0.0, le=1.0)
    review_rate_regression_threshold: float = Field(default=0.05, ge=0.0, le=1.0)
    dimension_change_tolerance: float = Field(default=0.5, ge=0.0)
    dimension_regression_threshold: float = Field(default=2.0, ge=0.0)
    improvement_threshold: float = Field(default=2.0, ge=0.0)
    significant_improvement_threshold: float = Field(default=10.0, ge=0.0)
    low_confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    critical_failure_types: set[FailureType] = Field(default_factory=lambda: {FailureType.POLICY_VIOLATION})
    critical_severities: set[Severity] = Field(default_factory=lambda: {Severity.CRITICAL})
