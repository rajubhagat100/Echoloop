
from ai_core.app.agents.state import EchoLoopState
from ai_core.app.schemas.scenario import AdversarialScenario
from ai_core.app.llm.base import LLMProvider
import uuid


def create_scenario_generator_node(provider: LLMProvider):
    def generate_adversarial_scenario(state: EchoLoopState) -> EchoLoopState:
        if state.get("error"):
            return state

        input_data = state["input"]
        failure = state["failure_analysis"]
        root_cause = state["root_cause_analysis"]
        digital_twin = state["digital_twin"]
        
        prompt = f"""
        Generate a realistic adversarial test scenario based on the following context.
        The scenario must attempt to reproduce the conditions that caused the original failure.
        
        Failure Type: {failure.failure_type if failure else 'Unknown'}
        Root Cause: {root_cause.root_cause if root_cause else 'Unknown'}
        
        Customer Digital Twin:
        Persona: {digital_twin.persona if digital_twin else 'Unknown'}
        Emotion: {digital_twin.emotion if digital_twin else 'Unknown'}
        Behaviors: {digital_twin.behaviors if digital_twin else 'Unknown'}
        
        Only add adversarial conditions relevant to the failure (do not randomly add every difficulty).
        """
        
        try:
            result = provider.generate_structured(prompt, AdversarialScenario)

            scenario = result.value
            # Ensure scenario ID is populated
            if not scenario.scenario_id or scenario.scenario_id == "mock_scenario_1":
                 pass # keep mock if it is mock
            else:
                 pass # could assign uuid if needed, but Pydantic handles it
            return {
                "adversarial_scenario": scenario,
                "retry_count": result.metadata.retry_count
            }

        except Exception as e:
            return {"error": f"AdversarialScenario Node Error: {str(e)}"}
            
    return generate_adversarial_scenario
