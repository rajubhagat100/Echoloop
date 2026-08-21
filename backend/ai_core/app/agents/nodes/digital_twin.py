from ai_core.app.agents.state import EchoLoopState
from ai_core.app.schemas.digital_twin import DigitalTwin
from ai_core.app.llm.base import LLMProvider


def create_digital_twin_node(provider: LLMProvider):
    def generate_digital_twin(state: EchoLoopState) -> EchoLoopState:
        if state.get("error"):
            return state

        input_data = state["input"]
        failure = state["failure_analysis"]
        root_cause = state["root_cause_analysis"]
        
        prompt = f"""
        Extract the Customer Digital Twin from this failed conversation.
        
        Transcript:
        {input_data.transcript}
        
        Failure Context:
        {failure.description if failure else 'None'}
        
        Root Cause:
        {root_cause.root_cause if root_cause else 'None'}
        
        Capture the customer's persona, intent, emotional state, speaking style, 
        behaviors, and known/unknown information specifically related to this failure.
        Do not invent generic personas unrelated to the transcript.
        """
        
        try:
            result = provider.generate_structured(prompt, DigitalTwin)
            return {
                "digital_twin": result.value,
                "retry_count": result.metadata.retry_count
            }
        except Exception as e:
            return {"error": f"DigitalTwin Node Error: {str(e)}"}
            
    return generate_digital_twin
