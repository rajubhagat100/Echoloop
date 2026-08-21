"""Frozen interface contracts for EchoLoop.

DO NOT alter the structure or keys of these contracts without team alignment:
- Ram (Agentic AI Lead): BackendToAIRequest, AIToBackendResponse
- Raiyan (ML / Eval Lead): EvaluationToBackendResponse
- Raju (Frontend Lead): BackendToFrontendResponse
"""

from typing import Any, Dict, List, Optional, Union
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class BackendToAIRequest(BaseModel):
    """Payload sent from Backend to Ram's LangGraph Agent."""
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    call_id: Union[str, UUID]
    transcript: Optional[str] = None
    audio_url: Optional[str] = None
    events: List[Any] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AIToBackendResponse(BaseModel):
    """Payload received by Backend from Ram's LangGraph Agent."""
    model_config = ConfigDict(extra="allow")

    failure_type: str
    root_cause: Optional[str] = None
    confidence: Optional[float] = None
    digital_twin: Dict[str, Any] = Field(default_factory=dict)
    scenario: Dict[str, Any] = Field(default_factory=dict)


class EvaluationToBackendResponse(BaseModel):
    """Payload received by Backend from Raiyan's Evaluator."""
    model_config = ConfigDict(extra="allow")

    score: Union[int, float]
    confidence_score: float
    failure_detected: bool
    human_review_required: bool
    reason: Optional[str] = None


class BackendToFrontendResponse(BaseModel):
    """Dashboard payload consumed by Raju's Frontend.

    Must NOT expose internal AI model prompts, chains, or execution traces.
    """
    model_config = ConfigDict(extra="allow")

    status: str
    failure: Dict[str, Any] = Field(default_factory=dict)
    root_cause: Dict[str, Any] = Field(default_factory=dict)
    evaluation: Dict[str, Any] = Field(default_factory=dict)
    regression_test: Dict[str, Any] = Field(default_factory=dict)
