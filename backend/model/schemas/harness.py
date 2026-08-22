"""Contracts for the evaluation harness and its 20 official test scenarios.

These are TEST EXPECTATIONS - they are never forced into the evaluator output.
The harness runs the real pipeline and compares expected vs actual to decide
pass/fail with meaningful per-field mismatch details.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, model_validator

from .common import (
    EvaluationStatus,
    FailureType,
    ReviewDecisionType,
    Severity,
)
from .input import ConversationTurn
from .result import EvaluationResult


class EvaluationTestCase(BaseModel):
    """A single deterministic evaluation scenario for the harness.

    Expected fields are assertions the harness compares against the actual
    pipeline output. A None expectation means that field is not asserted.
    """

    test_id: str = Field(pattern=r"^TEST-\d{3}$", description="e.g. TEST-001.")
    name: str = Field(min_length=1, description="Short human-readable name.")
    category: str = Field(min_length=1, description="Scenario category, e.g. HALLUCINATION.")
    description: str = Field(default="", description="What this test verifies.")
    user_input: str = Field(min_length=1)
    expected_behavior: str = Field(min_length=1)
    expected_result: str = Field(min_length=1)
    actual_response: str = Field(min_length=1)
    conversation_context: list[ConversationTurn] = Field(default_factory=list)
    scenario: str = Field(min_length=1, description="Scenario key used by mock pipelines.")

    expected_failure_type: FailureType | None = Field(
        default=None, description="Expected failure type, or None to skip the check."
    )
    expected_failure_detected: bool | None = Field(
        default=None, description="Expected failure_detected flag, or None to skip."
    )
    expected_status: EvaluationStatus | None = Field(
        default=None, description="Expected pass/fail status, or None to skip."
    )
    expected_review_decision: ReviewDecisionType | None = Field(
        default=None, description="Expected review decision, or None to skip."
    )
    min_score: float | None = Field(default=None, ge=0.0, le=100.0)
    max_score: float | None = Field(default=None, ge=0.0, le=100.0)
    min_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    max_confidence: float | None = Field(default=None, ge=0.0, le=1.0)

    severity: Severity = Field(default=Severity.LOW)
    tags: list[str] = Field(default_factory=list)
    enabled: bool = Field(default=True)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate(self) -> "EvaluationTestCase":
        if self.min_score is not None and self.max_score is not None and self.min_score > self.max_score:
            raise ValueError("min_score must be <= max_score")
        if self.min_confidence is not None and self.max_confidence is not None and self.min_confidence > self.max_confidence:
            raise ValueError("min_confidence must be <= max_confidence")
        return self

    def to_evaluation_input(self, agent_version: str):
        """Build the EvaluationInput this test feeds into the pipeline."""
        from .input import EvaluationInput

        return EvaluationInput(
            call_id=f"{self.test_id}",
            agent_version=agent_version,
            user_input=self.user_input,
            expected_behavior=self.expected_behavior,
            expected_result=self.expected_result,
            actual_response=self.actual_response,
            conversation_context=self.conversation_context,
            scenario=self.scenario,
            metadata={"test_id": self.test_id, "category": self.category},
        )

    # Mark as non-collectable so pytest never mistakes this schema for a test class.
    __test__ = False


class TestMismatch(BaseModel):
    """A single field-level expectation mismatch explaining why a test failed."""

    field: str = Field(description="The assertion field, e.g. 'failure_type'.")
    expected: Any = Field(default=None, description="Expected value (per the test definition).")
    actual: Any = Field(default=None, description="Actual value (from the pipeline).")
    reason: str = Field(description="Why the expectation was not met.")


class EvaluationTestResult(BaseModel):
    """Outcome of running one test case through the evaluation pipeline."""

    test_id: str = Field(min_length=1)
    test_name: str = Field(default="")
    passed: bool = Field(description="True when all expectations were met and no error occurred.")
    evaluation: EvaluationResult | None = Field(default=None)
    score: float | None = Field(default=None, ge=0.0, le=100.0)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    failure_detected: bool | None = Field(default=None)
    failure_type: FailureType | None = Field(default=None)
    severity: Severity | None = Field(default=None)
    review_decision: ReviewDecisionType | None = Field(default=None)
    execution_time_ms: int = Field(default=0, ge=0)
    error: str | None = Field(default=None)
    mismatch_details: list[TestMismatch] = Field(default_factory=list)

    # Mark as non-collectable so pytest never mistakes this schema for a test class.
    __test__ = False


class TestError(BaseModel):
    """A test that crashed during execution (distinct from an evaluation failure)."""

    test_id: str = Field(min_length=1)
    error: str = Field(min_length=1)
    execution_time_ms: int = Field(default=0, ge=0)

    # Mark as non-collectable so pytest never mistakes this schema for a test class.
    __test__ = False


class TestRunResult(BaseModel):
    """Aggregate summary of a full harness run over the official test suite."""

    run_id: str = Field(min_length=1)
    agent_version: str = Field(min_length=1)
    started_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )
    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), description="ISO-8601 UTC timestamp."
    )
    total_tests: int = Field(ge=0)
    passed_tests: int = Field(ge=0)
    failed_tests: int = Field(ge=0)
    execution_errors: int = Field(ge=0, description="Tests that crashed, distinct from failures.")
    pass_rate: float = Field(ge=0.0, le=1.0)
    average_score: float = Field(ge=0.0, le=100.0)
    median_score: float = Field(ge=0.0, le=100.0)
    min_score: float = Field(ge=0.0, le=100.0)
    max_score: float = Field(ge=0.0, le=100.0)
    average_confidence: float = Field(ge=0.0, le=1.0)
    min_confidence: float = Field(ge=0.0, le=1.0)
    failure_rate: float = Field(ge=0.0, le=1.0, description="Tests with a detected failure / total.")
    review_rate: float = Field(ge=0.0, le=1.0, description="Tests requiring review / total.")
    human_review_rate: float = Field(ge=0.0, le=1.0)
    re_evaluation_rate: float = Field(ge=0.0, le=1.0)
    escalation_rate: float = Field(ge=0.0, le=1.0)
    insufficient_evidence_rate: float = Field(ge=0.0, le=1.0)
    failure_distribution: dict[str, int] = Field(
        default_factory=dict, description="Count of each detected failure type."
    )
    severity_distribution: dict[str, int] = Field(
        default_factory=dict, description="Count of each severity across results."
    )
    dimension_averages: dict[str, float] = Field(
        default_factory=dict, description="Average score per evaluation dimension."
    )
    results: list[EvaluationTestResult] = Field(default_factory=list)
    errors: list[TestError] = Field(default_factory=list)

    # Mark as non-collectable so pytest never mistakes this schema for a test class.
    __test__ = False
