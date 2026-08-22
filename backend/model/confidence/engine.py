"""Deterministic, stateless confidence engine.

Answers the question: "how reliable is OUR evaluation of this agent?"
Not "how confident is the agent". Combines four deterministic factors with
configurable weights, then derives the level, threshold decision and a
basic human-review flag (fully expanded by Module 6).
"""

from __future__ import annotations

from collections.abc import Mapping

from model.schemas import (
    ConfidenceLevel,
    ConfidenceResult,
    EvaluationInput,
    JudgeResult,
    ScoreResult,
)

from .config import ConfidenceConfig
from .consistency import calculate_score_consistency
from .context import calculate_context_completeness
from .evidence import calculate_evidence_quality
from .validators import (
    CONFIDENCE_FACTORS,
    validate_confidence_weights,
    validate_factor,
)

_LOW_JUDGE_CONFIDENCE = 0.60
_WEAK_EVIDENCE = 0.50
_LOW_SCORE_CONSISTENCY = 0.60
_INCOMPLETE_CONTEXT = 0.70


def _clip(value: float) -> float:
    return max(0.0, min(1.0, value))


def _collect_uncertainty_reasons(
    factors: Mapping[str, float],
    confidence: float,
    threshold: float,
    above_threshold: bool,
) -> list[str]:
    reasons: list[str] = []
    if factors["judge_confidence"] < _LOW_JUDGE_CONFIDENCE:
        reasons.append("Low judge self-confidence")
    if factors["evidence_quality"] < _WEAK_EVIDENCE:
        reasons.append("Weak or missing evaluation evidence")
    if factors["score_consistency"] < _LOW_SCORE_CONSISTENCY:
        reasons.append("Dimension scores are highly inconsistent")
    if factors["context_completeness"] < _INCOMPLETE_CONTEXT:
        reasons.append("Evaluation context is incomplete")
    if not above_threshold:
        reasons.append(f"Confidence {confidence} below threshold {threshold}")
    return reasons


class ConfidenceEngine:
    """Stateless confidence engine. Safe to share across requests."""

    def calculate(
        self,
        evaluation_input: EvaluationInput,
        judge_result: JudgeResult,
        score_result: ScoreResult,
        config: ConfidenceConfig | None = None,
    ) -> ConfidenceResult:
        """Compute evaluation reliability from a judge, a score and the input."""

        factors: dict[str, float] = {
            "judge_confidence": judge_result.confidence,
            "evidence_quality": calculate_evidence_quality(judge_result.evidence),
            "score_consistency": calculate_score_consistency(score_result.dimension_scores),
            "context_completeness": calculate_context_completeness(evaluation_input.model_dump()),
        }
        return self.combine(factors, config)

    def combine(
        self,
        factors: Mapping[str, float],
        config: ConfidenceConfig | None = None,
    ) -> ConfidenceResult:
        """Combine precomputed factors into a ConfidenceResult.

        Validates every factor and the configured weights, then derives the
        final confidence, level, threshold decision and human-review flag.
        """

        cfg = config or ConfidenceConfig()
        weights = validate_confidence_weights(cfg.weights)

        validated: dict[str, float] = {
            name: validate_factor(factors[name], name) for name in CONFIDENCE_FACTORS
        }

        precise = sum(validated[name] * weights[name] for name in CONFIDENCE_FACTORS)
        confidence = round(_clip(precise), cfg.rounding_precision)
        above_threshold = confidence >= cfg.confidence_threshold

        return ConfidenceResult(
            confidence=confidence,
            confidence_score=int(round(confidence * 100)),
            level=self._classify_level(confidence, cfg.level_thresholds),
            threshold=cfg.confidence_threshold,
            above_threshold=above_threshold,
            human_review_required=not above_threshold,
            factors=dict(validated),
            uncertainty_reasons=_collect_uncertainty_reasons(
                validated, confidence, cfg.confidence_threshold, above_threshold
            ),
            weights=dict(weights),
        )

    @staticmethod
    def _classify_level(confidence: float, thresholds: Mapping[ConfidenceLevel, float]) -> ConfidenceLevel:
        ordered = sorted(thresholds.items(), key=lambda item: float(item[1]), reverse=True)
        for level, lower_bound in ordered:
            if confidence >= float(lower_bound):
                return level
        return ordered[-1][0]  # pragma: no cover - lowest bound is <= 0
