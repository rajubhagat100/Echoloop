import json
from ai_core.app.agents.state import EchoLoopState
from ai_core.app.schemas.failure import FailureAnalysis
from ai_core.app.llm.base import LLMProvider


def create_analyzer_node(provider: LLMProvider):
    def analyze_conversation(state: EchoLoopState) -> EchoLoopState:
        input_data = state["input"]
        prompt = f"""
        Analyze the following conversation to determine if it failed.
        
        Transcript:
        {input_data.transcript}
        
        Expected Outcome: {input_data.expected_outcome or 'Unknown'}
        Actual Outcome: {input_data.actual_outcome or 'Unknown'}
        
        Determine if the conversation failed, categorize the failure, provide a description,
        extract evidence snippets, and provide a confidence score.
        """
        
        try:
            result = provider.generate_structured(prompt, FailureAnalysis)
            return {
                "failure_analysis": result.value,
                "retry_count": result.metadata.retry_count
            }
        except Exception as e:
            return {"error": f"FailureAnalysis Node Error: {str(e)}"}
            
    return analyze_conversation
