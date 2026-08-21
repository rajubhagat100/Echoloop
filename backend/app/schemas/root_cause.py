from pydantic import BaseModel, Field
from typing import List


class RootCauseAnalysis(BaseModel):
    root_cause: str = Field(description="The primary identified root cause of failure.")
    causal_chain: List[str] = Field(description="Step-by-step causal chain explaining why the failure happened.")
    contributing_factors: List[str] = Field(description="Secondary or environmental factors contributing to failure.")
    confidence: float = Field(description="Confidence score in the root cause analysis (0.0 to 1.0).")
