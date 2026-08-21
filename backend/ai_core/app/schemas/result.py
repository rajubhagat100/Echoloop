from pydantic import BaseModel, Field
from typing import Optional, Literal
from .failure import FailureAnalysis
from .root_cause import RootCauseAnalysis
from .digital_twin import DigitalTwin
from .scenario import AdversarialScenario


class PipelineMetadata(BaseModel):
    model: str
    duration_ms: int
    retry_count: int


class EchoLoopResult(BaseModel):
    status: Literal["completed", "failed", "partial"] = Field(description="Status of the pipeline execution.")
    call_id: str
    failure_analysis: Optional[FailureAnalysis] = None
    root_cause_analysis: Optional[RootCauseAnalysis] = None
    digital_twin: Optional[DigitalTwin] = None
    adversarial_scenario: Optional[AdversarialScenario] = None
    pipeline_metadata: PipelineMetadata
    error: Optional[str] = None
