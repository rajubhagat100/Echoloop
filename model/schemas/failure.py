"""Contracts for the failure detection engine.

Failure detection answers: "did the agent fail, and what kind of failure?"
It is distinct from scoring (how well) and confidence (how reliable the
evaluation is).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator

from .common import FailureType, Severity

#: Failure severity reuses the shared Severity enum (NONE..CRITICAL).
FailureSeverity = Severity


class FailureEvidence(BaseModel):
    """A single piece of evidence supporting a detected failure.

    Structured as expected -> actual -> reason so downstream consumers can
    explain the failure without re-deriving it.
    """

    expected: str = Field(description="What was expected.")
    actual: str = Field(description="What actually happened.")
    reason: str = Field(description="Why this represents a failure.")
    signal: str | None = Field(
        default=None, description="Which evaluation signal supports this (e.g. 'correctness=35')."
    )

    def to_text(self) -> str:
        """Flatten the evidence into a single human-readable string."""
        details = f" (expected={self.expected}; actual={self.actual})"
        signal = f" [signal: {self.signal}]" if self.signal else ""
        return f"{self.reason}{details}{signal}"


class FailureResult(BaseModel):
    """Outcome of failure detection for a single evaluation.

    ``failure_type`` is the primary failure (``NONE`` when none detected);
    additional simultaneous failures are kept in ``secondary_failures``.
    ``confidence`` is confidence in THIS failure classification, not the
    overall evaluation confidence.
    """

    failure_detected: bool = Field(description="Whether a failure was detected.")
    failure_type: FailureType = Field(
        default=FailureType.NONE, description="Primary failure category (NONE when no failure)."
    )
    severity: FailureSeverity = Field(
        default=Severity.NONE, description="Failure severity (score severity is a separate concept)."
    )
    confidence: float = Field(
        ge=0.0, le=1.0, description="Confidence in the failure classification (0-1)."
    )
    evidence: list[FailureEvidence] = Field(
        default_factory=list, description="Structured evidence supporting the verdict."
    )
    reason: str = Field(default="", description="Human-readable summary of the verdict.")
    recommended_action: str | None = Field(
        default=None, description="Suggested next action for this failure, if any."
    )
    source_dimension: str | None = Field(
        default=None, description="Dimension that most directly indicates the failure."
    )
    detection_rule: str | None = Field(default=None, description="Rule that produced this verdict.")
    primary_failure: FailureType | None = Field(
        default=None, description="Alias of the primary failure for downstream integration."
    )
    secondary_failures: list[FailureType] = Field(
        default_factory=list, description="Additional failures detected alongside the primary one."
    )
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_consistency(self) -> "FailureResult":
        if self.failure_detected and self.failure_type == FailureType.NONE:
            raise ValueError("failure_detected is True but failure_type is NONE")
        if self.primary_failure is None and self.failure_type != FailureType.NONE:
            self.primary_failure = self.failure_type
        return self

    def evidence_texts(self) -> list[str]:
        """Flat list of evidence strings for simple downstream integration."""
        return [item.to_text() for item in self.evidence]
