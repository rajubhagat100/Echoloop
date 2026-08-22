"""Re-evaluation contract builders.

The engine can request another evaluation pass without actually calling an
LLM. This module only builds the structured request (Module 7+ can execute it).
"""

from __future__ import annotations

from model.schemas import ReEvaluationRequest, ReviewTrigger

INDEPENDENT_SECOND_PASS = "independent_second_pass"
ADDITIONAL_EVIDENCE = "collect_additional_evidence"


def build_re_evaluation_request(
    *,
    reason: str,
    trigger: ReviewTrigger | None = None,
    method: str = INDEPENDENT_SECOND_PASS,
) -> ReEvaluationRequest:
    """Create a structured request for another evaluation pass."""
    return ReEvaluationRequest(
        re_evaluation_required=True,
        reason=reason,
        recommended_method=method,
        trigger=trigger,
    )
