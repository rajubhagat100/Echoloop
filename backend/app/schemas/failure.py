from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class FailureCategory(str, Enum):
    ASR_ERROR = "ASR_ERROR"
    LLM_REASONING_ERROR = "LLM_REASONING_ERROR"
    CONTEXT_LOSS = "CONTEXT_LOSS"
    TOOL_FAILURE = "TOOL_FAILURE"
    CONVERSATION_RECOVERY_FAILURE = "CONVERSATION_RECOVERY_FAILURE"
    POLICY_FAILURE = "POLICY_FAILURE"
    HALLUCINATION = "HALLUCINATION"
    INTENT_MISUNDERSTANDING = "INTENT_MISUNDERSTANDING"
    UNKNOWN = "UNKNOWN"


class FailureAnalysis(BaseModel):
    failed: bool = Field(description="Whether the conversation actually failed.")
    failure_type: FailureCategory = Field(description="The categorized type of failure.")
    description: str = Field(description="Detailed description of the failure.")
    evidence: List[str] = Field(description="Evidence snippets from the transcript proving the failure.")
    confidence: float = Field(description="Confidence score of the failure analysis (0.0 to 1.0).")


class RootCauseCreate(BaseModel):
    description: str
    details: Dict[str, Any] = Field(default_factory=dict)


class RootCauseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    failure_id: UUID
    description: str
    details: Optional[Dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime


class DigitalTwinCreate(BaseModel):
    scenario: Dict[str, Any] = Field(default_factory=dict)


class DigitalTwinResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    failure_id: UUID
    scenario: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class FailureCreate(BaseModel):
    call_id: UUID
    failure_type: str
    root_cause: Optional[str] = None
    confidence: Optional[float] = None
    status: str = "completed"


class FailureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    call_id: UUID
    failure_type: str
    root_cause: Optional[str] = None
    confidence: Optional[float] = None
    status: str = "completed"
    created_at: datetime
    root_causes: List[RootCauseResponse] = Field(default_factory=list)
    digital_twins: List[DigitalTwinResponse] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    call_id: UUID


class AnalyzeResponse(BaseModel):
    status: str
    task_id: Optional[str] = None
    call_id: UUID
    failure_id: Optional[UUID] = None
    message: str

class FailureStatusUpdate(BaseModel):
    status: str

class ReplayResponse(BaseModel):
    status: str
    task_id: str
    message: str
