"""Deterministic score-consistency estimation.

Measures how internally consistent the judge's dimension scores are using
the coefficient of variation (CV = stddev / mean) over the 0-100 dimension
scores.

    consistency = 1 - CV / 2, clipped to [0, 1]

Rationale:
- identical scores       -> CV = 0   -> consistency = 1.0
- one outlier dimension  -> CV grows -> consistency drops
- all-zero scores        -> mean = 0 -> consistency = 1.0 (perfectly uniform)

This measures uncertainty, NOT correctness: a legitimately low single
dimension lowers confidence but is never declared "wrong" here.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from model.schemas.dimensions import DIMENSIONS

#: CV at which consistency is considered zero (i.e. fully dispersed).
MAX_CV = 2.0


def _clip(value: float) -> float:
    return max(0.0, min(1.0, value))


def calculate_score_consistency(scores: Mapping[str, float]) -> float:
    """Return a 0.0-1.0 estimate of dimension-score consistency."""

    values = [float(scores[name]) for name in DIMENSIONS if name in scores and scores[name] is not None]
    if not values:
        return 0.0

    mean = sum(values) / len(values)
    if mean == 0.0:
        return 1.0

    variance = sum((value - mean) ** 2 for value in values) / len(values)
    stddev = math.sqrt(variance)
    cv = stddev / mean

    return _clip(1.0 - cv / MAX_CV)
