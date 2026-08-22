"""Deterministic, stateless scoring engine.

Given a JudgeResult (or a plain scores dict) and a ScoringConfig, produces a
ScoreResult: weighted overall score, per-dimension contributions, pass/fail,
performance category and score-based severity.

Rules:
- Pure arithmetic only. No LLM, no I/O, no randomness.
- Calculations stay internally precise; only the final overall score is
  rounded to ``rounding_precision`` decimals.
- When a dimension is not applicable (recovery with
  ``recovery_applicable == False``), it is excluded and the remaining weights
  are renormalized to sum to 1.0.
"""

from __future__ import annotations

from collections.abc import Mapping

from model.schemas import (
    DimensionContribution,
    EvaluationStatus,
    JudgeResult,
    PerformanceCategory,
    ScoreResult,
    Severity,
)
from model.schemas.dimensions import DIMENSIONS

from .config import ScoringConfig
from .errors import InvalidScoresError, ScoringError
from .validators import validate_scores, validate_weights


def _renormalize_weights(weights: dict[str, float], excluded: set[str]) -> dict[str, float]:
    """Rescale weights over the dimensions that were actually scored."""
    if not excluded:
        return dict(weights)
    kept = {name: w for name, w in weights.items() if name not in excluded}
    total = sum(kept.values())
    if total <= 0:
        raise ScoringError("Cannot renormalize weights: no scored dimension has positive weight")
    return {name: w / total for name, w in kept.items()}


def _classify(
    score: float,
    thresholds: Mapping[PerformanceCategory | Severity, float],
) -> PerformanceCategory | Severity:
    """Return the label of the highest threshold the score meets.

    Thresholds are validated to be strictly descending, so the first match is
    deterministic and unambiguous.
    """
    ordered = sorted(thresholds.items(), key=lambda item: float(item[1]), reverse=True)
    for label, lower_bound in ordered:
        if score >= float(lower_bound):
            return label
    return ordered[-1][0]  # pragma: no cover - lowest bound is <= 0, always reachable


class ScoringEngine:
    """Stateless scoring engine. Safe to share across requests."""

    def calculate(
        self,
        judge_result: JudgeResult,
        config: ScoringConfig | None = None,
    ) -> ScoreResult:
        """Score a JudgeResult. Handles not-applicable dimensions (None)."""

        cfg = config or ScoringConfig()
        return self.calculate_scores(judge_result.to_dimension_scores(), cfg)

    def calculate_scores(
        self,
        scores: Mapping[str, float | None],
        config: ScoringConfig | None = None,
    ) -> ScoreResult:
        """Score a raw scores map (``None`` values are treated as not applicable).

        Raises ``InvalidScoresError`` for missing/out-of-range/non-numeric
        values (only ``recovery`` may legitimately be ``None``).
        """

        cfg = config or ScoringConfig()
        weights = validate_weights(cfg.weights)

        scores = dict(scores)
        missing = sorted(set(DIMENSIONS) - set(scores))
        extra = sorted(set(scores) - set(DIMENSIONS))
        if missing or extra:
            raise InvalidScoresError(
                f"score keys must cover exactly the dimensions (missing={missing}, extra={extra})"
            )
        for name, value in scores.items():
            if value is None and name != "recovery":
                raise InvalidScoresError(
                    f"score for {name!r} cannot be None; only 'recovery' may be not applicable"
                )

        applicable = {name: value for name, value in scores.items() if value is not None}
        validated = validate_scores(applicable)
        excluded = set(scores) - set(applicable)
        effective_weights = _renormalize_weights(weights, excluded)

        # Internal precision: the overall score is computed from unrounded
        # contributions. Only the user-facing values are rounded.
        precise_contributions = {
            name: validated[name] * effective_weights[name] for name in validated
        }
        overall_precise = sum(precise_contributions.values())
        overall_score = round(overall_precise, cfg.rounding_precision)

        status = (
            EvaluationStatus.PASS if overall_score >= cfg.pass_threshold else EvaluationStatus.FAIL
        )
        category = _classify(overall_score, cfg.category_thresholds)
        severity = _classify(overall_score, cfg.severity_thresholds)
        assert isinstance(category, PerformanceCategory)
        assert isinstance(severity, Severity)

        weighted_contributions = {
            name: round(value, cfg.rounding_precision)
            for name, value in precise_contributions.items()
        }
        dimension_contributions = {
            name: DimensionContribution(
                raw_score=validated[name],
                weight=effective_weights[name],
                contribution=weighted_contributions[name],
            )
            for name in validated
        }

        return ScoreResult(
            dimension_scores=dict(validated),
            weighted_contributions=weighted_contributions,
            dimension_contributions=dimension_contributions,
            overall_score=overall_score,
            status=status,
            performance_category=category,
            severity=severity,
            weights=effective_weights,
            pass_threshold=cfg.pass_threshold,
            rounding_precision=cfg.rounding_precision,
        )
