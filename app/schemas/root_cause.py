from pydantic import BaseModel, Field
from typing import List

class RootCauseAnalysis(BaseModel):
    root_cause: str = Field(description="The primary fundamental reason for the failure.")
    causal_chain: List[str] = Field(description="Step-by-step causal chain leading to the failure.")
    contributing_factors: List[str] = Field(description="Other factors that contributed to the failure but were not the root cause.")
    confidence: float = Field(description="Confidence score of the root cause analysis (0.0 to 1.0).")
