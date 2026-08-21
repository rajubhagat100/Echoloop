
from app.agents.state import EchoLoopState
from app.schemas.scenario import AdversarialScenario
from app.llm.base import LLMProvider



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

            return {"adversarial_scenario": result}

        except Exception as e:
            return {"error": f"AdversarialScenario Node Error: {str(e)}"}
            
    return generate_adversarial_scenario
