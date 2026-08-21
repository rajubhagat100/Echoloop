from pydantic import BaseModel, Field
from typing import List
from enum import Enum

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
