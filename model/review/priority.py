"""Deterministic review-priority resolution.

The review priority is the highest per-trigger priority among the triggers
that fired, with one configurable escalation: very low evaluation confidence
raises the LOW_EVALUATION_CONFIDENCE base priority.
"""

from __future__ import annotations

from model.schemas import ReviewPriority, ReviewTrigger

from .config import HandleBeingWrongConfig


def resolve_review_priority(
    triggers: list[ReviewTrigger],
    confidence: float,
    config: HandleBeingWrongConfig,
) -> ReviewPriority:
    """Return the highest review priority across the fired triggers."""

    highest = ReviewPriority.LOW
    for trigger in triggers:
        priority = config.trigger_review_priorities[trigger]
        if trigger == ReviewTrigger.LOW_EVALUATION_CONFIDENCE:
            if confidence < config.low_confidence_priority_escalation and priority < ReviewPriority.HIGH:
                priority = ReviewPriority.HIGH
        if priority > highest:
            highest = priority
    return highest
