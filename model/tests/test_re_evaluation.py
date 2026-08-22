"""Tests for the ReEvaluationRequest contract builders."""

from __future__ import annotations

from model.review import (
    ADDITIONAL_EVIDENCE,
    INDEPENDENT_SECOND_PASS,
    build_re_evaluation_request,
)
from model.schemas import ReEvaluationRequest, ReviewTrigger


class TestReEvaluationBuilder:
    def test_default_method(self) -> None:
        request = build_re_evaluation_request(reason="Conflict.")
        assert isinstance(request, ReEvaluationRequest)
        assert request.re_evaluation_required is True
        assert request.recommended_method == INDEPENDENT_SECOND_PASS
        assert request.trigger is None

    def test_with_trigger_and_method(self) -> None:
        request = build_re_evaluation_request(
            reason="Ambiguous.",
            trigger="ambiguous_expectation",
            method=ADDITIONAL_EVIDENCE,
        )
        assert request.trigger == ReviewTrigger.AMBIGUOUS_EXPECTATION
        assert request.recommended_method == ADDITIONAL_EVIDENCE

    def test_constants(self) -> None:
        assert INDEPENDENT_SECOND_PASS == "independent_second_pass"
        assert ADDITIONAL_EVIDENCE == "collect_additional_evidence"
