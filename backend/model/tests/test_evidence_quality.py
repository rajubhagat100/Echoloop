"""Tests for the deterministic evidence-quality calculator."""

from __future__ import annotations

import pytest

from model.confidence import calculate_evidence_quality


class TestEvidenceQuality:
    def test_no_evidence(self) -> None:
        assert calculate_evidence_quality([]) == 0.0
        assert calculate_evidence_quality(["", "   "]) == 0.0

    def test_empty_strings_filtered(self) -> None:
        result = calculate_evidence_quality(["Agent said x.", "", "   "])
        assert result > 0.0

    def test_weak_generic_evidence_is_low(self) -> None:
        result = calculate_evidence_quality(["good"])
        assert 0.3 <= result <= 0.5

    def test_specific_evidence_is_higher_than_generic(self) -> None:
        generic = calculate_evidence_quality(["good"])
        specific = calculate_evidence_quality(["Agent confirmed the refund of $49.99."])
        assert specific > generic + 0.2

    def test_specific_single_evidence_around_07(self) -> None:
        result = calculate_evidence_quality(["Agent confirmed the refund of $49.99."])
        assert 0.6 <= result <= 0.85

    def test_strong_multiple_evidence_is_higher(self) -> None:
        one = calculate_evidence_quality(["Agent confirmed the refund of $49.99."])
        many = calculate_evidence_quality(
            [
                "Agent verified order #4832 in the CRM and confirmed the duplicate charge.",
                "Agent issued a refund of exactly $49.99 as required by policy.",
                "The refund confirmation receipt was provided to the customer.",
            ]
        )
        assert many > one

    def test_long_generic_not_rewarded(self) -> None:
        verbose_generic = calculate_evidence_quality(
            ["The agent clearly handled the response well and nicely overall."]
        )
        concise_specific = calculate_evidence_quality(["Refund of $49.99 issued."])
        assert concise_specific > verbose_generic

    def test_never_above_one(self) -> None:
        evidence = [
            "Agent verified account #123456 in the CRM and confirmed the duplicate charge on invoice #99887.",
            "Agent issued a full refund of exactly $49.99 USD as required by the refund policy.",
            "The customer was informed that the refund will reflect within 3-5 business days.",
        ]
        assert calculate_evidence_quality(evidence) <= 1.0

    def test_never_below_zero(self) -> None:
        assert calculate_evidence_quality(["anything"]) >= 0.0
