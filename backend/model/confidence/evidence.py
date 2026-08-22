"""Deterministic evidence-quality estimation.

Evidence quality measures how strongly the available judge evidence supports
the evaluation. It rewards specificity, not verbosity: a concise item quoting
a number or an actual statement is worth more than a long generic paragraph.

Formula (all deterministic, no LLM):

- No non-empty evidence items                    -> 0.0
- Each non-empty item gets a specificity score:
    + 0.45 if len >= 60 chars, +0.30 if >= 30, +0.15 if >= 12
    + 0.25 if it contains a digit
    + 0.20 if it contains a quote/colon/currency symbol
    generic filler words halve the score
    floor of 0.35 for any non-empty item (presence has value)
- evidence_quality = mean(specificity) * 0.85 + 0.15 * min(count, 3) / 3
"""

from __future__ import annotations

from collections.abc import Iterable

_GENERIC_WORDS = ("good response", "well handled", "fine", "clearly", "okay", "ok ", "nice")


def _clip(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _specificity(item: str) -> float:
    item = item.strip()
    if not item:
        return 0.0

    score = 0.0
    length = len(item)
    if length >= 60:
        score += 0.45
    elif length >= 30:
        score += 0.30
    elif length >= 12:
        score += 0.15

    if any(char.isdigit() for char in item):
        score += 0.25
    if any(char in item for char in ('"', "'", ":", "$", "₹")):
        score += 0.20

    lowered = item.lower()
    if any(generic in lowered for generic in _GENERIC_WORDS):
        score *= 0.5

    return max(0.35, min(1.0, score))


def calculate_evidence_quality(evidence: Iterable[str]) -> float:
    """Return a 0.0-1.0 estimate of how strong the evidence is."""

    items = [item.strip() for item in evidence if item and item.strip()]
    if not items:
        return 0.0

    mean_specificity = sum(_specificity(item) for item in items) / len(items)
    count_bonus = 0.15 * min(len(items), 3) / 3
    return _clip(mean_specificity * 0.85 + count_bonus)
