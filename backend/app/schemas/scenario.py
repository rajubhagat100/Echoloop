from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class AdversarialScenario(BaseModel):
    scenario_id: Optional[str] = Field(default=None, description="Unique identifier for the scenario.")
    objective: str = Field(description="Goal of this test scenario.")
    difficulty: str = Field(description="Difficulty level (easy, medium, hard, adversarial).")
    customer_behavior: List[str] = Field(description="Behaviors to simulate during the test replay.")
    environment: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Environmental conditions for simulation.")
    success_criteria: List[str] = Field(description="Criteria that indicate the agent passed the scenario.")
    failure_conditions: List[str] = Field(description="Conditions that indicate the agent failed the scenario.")
