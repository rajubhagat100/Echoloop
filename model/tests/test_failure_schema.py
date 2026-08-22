"""Schema tests for FailureEvidence and the Module 5 FailureResult."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from model.schemas import FailureEvidence, FailureResult, FailureType, Severity


class TestFailureEvidence:
    def test_valid_evidence(self) -> None:
        item = FailureEvidence(
            expected="Use Python.",
            actual="Used Java.",
            reason="Context ignored.",
            signal="context_handling=20",
        )
        assert item.to_text() == "Context ignored. (expected=Use Python.; actual=Used Java.) [signal: context_handling=20]"

    def test_required_fields(self) -> None:
        with pytest.raises(ValidationError):
            FailureEvidence(expected="x", actual="y")

    def test_signal_optional(self) -> None:
        item = FailureEvidence(expected="a", actual="b", reason="c")
        assert item.signal is None


class TestFailureResult:
    def test_no_failure_defaults(self) -> None:
        result = FailureResult(failure_detected=False, confidence=0.9)
        assert result.failure_type == FailureType.NONE
        assert result.severity == Severity.NONE
        assert result.recommended_action is None
        assert result.evidence == []
        assert result.secondary_failures == []
        assert result.primary_failure is None

    def test_detected_with_none_type_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, confidence=0.5)

    def test_primary_auto_sync(self) -> None:
        result = FailureResult(failure_detected=True, failure_type="context_loss", severity="medium", confidence=0.8)
        assert result.primary_failure == FailureType.CONTEXT_LOSS

    def test_primary_explicit_override(self) -> None:
        result = FailureResult(
            failure_detected=True,
            failure_type="context_loss",
            severity="medium",
            confidence=0.8,
            primary_failure="context_loss",
            secondary_failures=["incomplete_response", "incorrect_answer"],
        )
        assert result.primary_failure == FailureType.CONTEXT_LOSS
        assert result.secondary_failures == [FailureType.INCOMPLETE_RESPONSE, FailureType.INCORRECT_ANSWER]

    def test_evidence_texts(self) -> None:
        result = FailureResult(
            failure_detected=True,
            failure_type="hallucination",
            severity="high",
            confidence=0.8,
            evidence=[{"expected": "a", "actual": "b", "reason": "c"}],
        )
        assert result.evidence_texts() == ["c (expected=a; actual=b)"]

    def test_bad_type_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, failure_type="crashed", confidence=0.5)

    def test_bad_severity_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, failure_type="hallucination", severity="explosive", confidence=0.5)

    def test_confidence_range_rejected(self) -> None:
        with pytest.raises(ValidationError):
            FailureResult(failure_detected=True, failure_type="hallucination", confidence=1.5)

    def test_roundtrip_json(self) -> None:
        result = FailureResult(
            failure_detected=True,
            failure_type="hallucination",
            severity="high",
            confidence=0.81,
            evidence=[{"expected": "a", "actual": "b", "reason": "c"}],
            recommended_action="Verify response against source evidence.",
        )
        rebuilt = FailureResult.model_validate_json(result.model_dump_json())
        assert rebuilt == result
