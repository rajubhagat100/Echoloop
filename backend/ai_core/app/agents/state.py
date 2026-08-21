from typing import TypedDict, Optional, Any, Annotated
import operator
from ai_core.app.schemas.conversation import ConversationInput
from ai_core.app.schemas.failure import FailureAnalysis
from ai_core.app.schemas.root_cause import RootCauseAnalysis
from ai_core.app.schemas.digital_twin import DigitalTwin
from ai_core.app.schemas.scenario import AdversarialScenario

class EchoLoopState(TypedDict):
    input: ConversationInput
    failure_analysis: Optional[FailureAnalysis]
    root_cause_analysis: Optional[RootCauseAnalysis]
    digital_twin: Optional[DigitalTwin]
    adversarial_scenario: Optional[AdversarialScenario]
    error: Optional[str]
    retry_count: Annotated[int, operator.add]
