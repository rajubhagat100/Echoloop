"""FailureDetector - deterministic coordinator over the individual rules.

Detects whether the agent failed, classifies the failure, assigns severity,
generates evidence, estimates classification confidence and recommends an
action. Stateless and provider-independent; interprets the Judge's semantic
output rather than calling another LLM.
"""

from __future__ import annotations

from model.schemas import (
    ConfidenceResult,
    EvaluationInput,
    FailureEvidence,
    FailureResult,
    FailureType,
    JudgeResult,
    ScoreResult,
    Severity,
)

from .config import FailureDetectionConfig
from .rules import (
    DETECTION_RULES,
    RuleHit,
    detect_unknown_failure,
)
from .severity import calculate_failure_severity


class FailureDetector:
    """Stateless failure detector. Safe to share across requests."""

    def detect(
        self,
        evaluation_input: EvaluationInput,
        judge_result: JudgeResult,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
        config: FailureDetectionConfig | None = None,
    ) -> FailureResult:
        """Run all rules, select the primary failure and build the result."""

        cfg = config or FailureDetectionConfig()

        hits = [
            hit
            for rule in DETECTION_RULES
            if (hit := rule(evaluation_input, judge_result, score_result, confidence_result, cfg)) is not None
        ]

        if not hits:
            unknown = detect_unknown_failure(evaluation_input, judge_result, score_result, confidence_result, cfg)
            if unknown is not None:
                hits = [unknown]

        if not hits:
            return self._no_failure(evaluation_input, score_result, confidence_result)

        primary = min(hits, key=lambda hit: cfg.rule_priority.index(hit.failure_type))
        secondary = [hit.failure_type for hit in hits if hit is not primary]

        detected = (
            cfg.classify_low_confidence_as_failure
            if primary.failure_type == FailureType.LOW_CONFIDENCE
            else True
        )

        source_score = None
        if primary.source_dimension is not None:
            source_score = score_result.dimension_scores.get(primary.source_dimension)
        severity = calculate_failure_severity(
            primary.failure_type,
            source_score,
            cfg.failure_severity[primary.failure_type],
            escalation_score=cfg.severity_escalation_score,
        )

        recommended_action = cfg.recommended_actions.get(primary.failure_type) if primary.failure_type != FailureType.NONE else None

        return FailureResult(
            failure_detected=detected,
            failure_type=primary.failure_type,
            severity=severity,
            confidence=round(primary.confidence, 2),
            evidence=primary.evidence,
            reason=primary.reason,
            recommended_action=recommended_action,
            source_dimension=primary.source_dimension,
            detection_rule=primary.rule_name,
            primary_failure=primary.failure_type,
            secondary_failures=secondary,
        )

    @staticmethod
    def _no_failure(
        evaluation_input: EvaluationInput,
        score_result: ScoreResult,
        confidence_result: ConfidenceResult,
    ) -> FailureResult:
        confidence = round(
            min(1.0, 0.5 * (score_result.overall_score / 100.0) + 0.5 * confidence_result.confidence),
            2,
        )
        evidence = [
            FailureEvidence(
                expected=evaluation_input.expected_behavior,
                actual=evaluation_input.actual_response,
                reason="No failure detected.",
                signal=f"overall_score={score_result.overall_score}",
            )
        ]
        return FailureResult(
            failure_detected=False,
            failure_type=FailureType.NONE,
            severity=Severity.NONE,
            confidence=confidence,
            evidence=evidence,
            reason="No failure detected.",
            recommended_action=None,
            source_dimension=None,
            detection_rule=None,
            primary_failure=None,
            secondary_failures=[],
        )
