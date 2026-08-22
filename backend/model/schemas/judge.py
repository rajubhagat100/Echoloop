"""Contracts for the Independent Judge model.

The judge must NOT blindly trust the agent's answer. It receives the
expected behavior/result alongside the actual response and produces
dimension scores plus a reasoning trace.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator

from .dimensions import DIMENSIONS

DimensionScores = dict[str, float]


class JudgeInput(BaseModel):
    """Input payload handed to a Judge implementation."""

    evaluation_id: str = Field(
        min_length=1, description="ID of the evaluation this judge call belongs to."
    )
    call_id: str = Field(min_length=1, description="ID of the underlying phone call.")
    user_input: str = Field(min_length=1, description="The user's utterance.")
    expected_behavior: str = Field(min_length=1, description="Behavior spec the agent should follow.")
    expected_result: str = Field(min_length=1, description="The correct/expected answer.")
    actual_response: str = Field(min_length=1, description="What the agent actually produced.")
    conversation_context: list[Any] = Field(
        default_factory=list,
        description="Serialized conversation history (kept opaque to the judge).",
    )
    scenario: str | None = None
    root_cause: str | None = None
    digital_twin: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class JudgeResult(BaseModel):
    """Structured output from a Judge implementation.

    All dimension scores are on a 0-100 scale. ``confidence`` is the
    judge's own estimate (0-1) of how reliable this verdict is.

    ``reasoning`` is a per-dimension auditable explanation (never private
    chain-of-thought). ``recovery`` is ``None`` when recovery was not
    applicable to the scenario, signalled explicitly by
    ``recovery_applicable == False``.
    """

    correctness: float = Field(ge=0.0, le=100.0)
    context_handling: float = Field(ge=0.0, le=100.0)
    recovery: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Recovery score; None when recovery is not applicable.",
    )
    policy_compliance: float = Field(ge=0.0, le=100.0)
    conversation_quality: float = Field(ge=0.0, le=100.0)
    reasoning: dict[str, str] = Field(
        description="Per-dimension auditable reasoning. Keys must cover all DIMENSIONS.",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Concrete quotes/observations supporting the verdict.",
    )
    confidence: float = Field(ge=0.0, le=1.0, description="Judge self-reported confidence (0-1).")
    recovery_applicable: bool = Field(
        default=True, description="Whether the scenario required recovery at all."
    )

    @model_validator(mode="after")
    def _validate_consistency(self) -> "JudgeResult":
        """Enforce recovery applicability and reasoning coverage invariants."""
        if self.recovery_applicable and self.recovery is None:
            raise ValueError("recovery must be provided when recovery_applicable is True")
        if not self.recovery_applicable and self.recovery is not None:
            raise ValueError("recovery must be None when recovery_applicable is False")

        expected = set(DIMENSIONS)
        present = set(self.reasoning)
        if present != expected:
            missing = sorted(expected - present)
            extra = sorted(present - expected)
            details = []
            if missing:
                details.append(f"missing={missing}")
            if extra:
                details.append(f"extra={extra}")
            raise ValueError(f"JudgeResult reasoning keys must be exactly DIMENSIONS ({', '.join(details)})")
        for dim in expected:
            if not self.reasoning.get(dim, "").strip():
                raise ValueError(f"JudgeResult reasoning for {dim!r} must not be empty")
        return self

    def to_dimension_scores(self) -> DimensionScores:
        """Return scores keyed by dimension name for the scoring engine.

        ``recovery`` may be ``None`` when it is not applicable; the scoring
        engine (Module 3) is responsible for handling that case.
        """
        return {name: getattr(self, name) for name in DIMENSIONS}

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump()
