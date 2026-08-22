"""Factory for EvaluationService."""

from __future__ import annotations

from model.confidence import ConfidenceEngine
from model.failure_detection import FailureDetector
from model.judge import LLMJudge, MockJudge
from model.review import ReviewDecisionEngine
from model.scoring import ScoringEngine
from model.service.evaluation_service import EvaluationService


def build_evaluation_service(
    provider_adapter=None,
    mock_mode: bool = False,
    model: str = "openai/gpt-oss-120b"
) -> EvaluationService:
    """Build a fully wired EvaluationService.
    
    If mock_mode is True or provider_adapter is None, uses MockJudge.
    Otherwise uses LLMJudge backed by the given provider_adapter.
    """
    if mock_mode or provider_adapter is None:
        judge = MockJudge()
    else:
        judge = LLMJudge(provider=provider_adapter, model=model)

    return EvaluationService(
        judge_model=judge,
        scoring_engine=ScoringEngine(),
        confidence_engine=ConfidenceEngine(),
        failure_detector=FailureDetector(),
        review_engine=ReviewDecisionEngine(),
    )
