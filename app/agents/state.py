from typing import TypedDict, Optional, Any, Annotated
import operator
from app.schemas.conversation import ConversationInput
from app.schemas.failure import FailureAnalysis
from app.schemas.root_cause import RootCauseAnalysis
from app.schemas.digital_twin import DigitalTwin
from app.schemas.scenario import AdversarialScenario

class EchoLoopState(TypedDict):
    input: ConversationInput
    failure_analysis: Optional[FailureAnalysis]
    root_cause_analysis: Optional[RootCauseAnalysis]
    digital_twin: Optional[DigitalTwin]
    adversarial_scenario: Optional[AdversarialScenario]
    error: Optional[str]
    retry_count: Annotated[int, operator.add]
