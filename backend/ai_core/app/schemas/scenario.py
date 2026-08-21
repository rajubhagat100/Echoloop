from pydantic import BaseModel, Field
from typing import List, Dict, Any

class AdversarialScenario(BaseModel):
    scenario_id: str = Field(description="A unique identifier for this generated scenario.")
    objective: str = Field(description="The main objective for the AI agent to succeed in this scenario.")
    difficulty: str = Field(description="Difficulty level (e.g., medium, high, extreme).")
    customer_behavior: List[str] = Field(description="Behaviors the customer persona should exhibit.")
    environment: Dict[str, Any] = Field(description="Environmental conditions to simulate.")
    success_criteria: List[str] = Field(description="Conditions that define a successful agent interaction.")
    failure_conditions: List[str] = Field(description="Conditions under which the agent fails the scenario.")
