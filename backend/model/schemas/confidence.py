"""Contract for the confidence engine output.

IMPORTANT: this is the confidence WE have in the evaluation, not the
confidence of the AI agent. A high agent score does NOT imply high
evaluation confidence.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .common import ConfidenceLevel
from .dimensions import DEFAULT_CONFIDENCE_THRESHOLD


class ConfidenceResult(BaseModel):
    """How reliable the evaluation of an agent response is.

    ``confidence`` is the 0-1 aggregate of several deterministic factors.
    When it drops below ``threshold`` the evaluation is flagged as
    requiring human review (``human_review_required``). Module 6 expands
    this into the full "Handle Being Wrong" mechanism.
    """

    confidence: float = Field(ge=0.0, le=1.0, description="Aggregated evaluation confidence (0-1).")
    confidence_score: int = Field(
        ge=0, le=100, description="Confidence expressed on a 0-100 scale."
    )
    level: ConfidenceLevel = Field(description="Confidence band (VERY_HIGH ... VERY_LOW).")
    threshold: float = Field(
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        ge=0.0,
        le=1.0,
        description="Configurable confidence threshold (0-1).",
    )
    above_threshold: bool = Field(
        description="True when confidence >= threshold.",
    )
    human_review_required: bool = Field(
        description="True when confidence < threshold (basic threshold rule).",
    )
    factors: dict[str, float] = Field(
        default_factory=dict,
        description="Individual confidence factors (judge_confidence, evidence_quality, ...).",
    )
    uncertainty_reasons: list[str] = Field(
        default_factory=list,
        description="Human-readable reasons why confidence may be uncertain.",
    )
    weights: dict[str, float] = Field(
        default_factory=dict,
        description="Factor weights used for this computation (audit trail).",
    )
