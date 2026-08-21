from ai_core.app.agents.state import EchoLoopState
from ai_core.app.schemas.root_cause import RootCauseAnalysis
from ai_core.app.llm.base import LLMProvider


def create_root_cause_node(provider: LLMProvider):
    def detect_root_cause(state: EchoLoopState) -> EchoLoopState:
        if state.get("error"):
            return state

        input_data = state["input"]
        failure = state["failure_analysis"]
        
        prompt = f"""
        Analyze the root cause of the following conversation failure.
        
        Transcript:
        {input_data.transcript}
        
        Failure Analysis:
        - Failed: {failure.failed}
        - Type: {failure.failure_type}
        - Description: {failure.description}
        
        Build a step-by-step causal chain explaining exactly WHY the agent failed.
        Distinguish between the root cause and contributing factors.
        """
        
        try:
            result = provider.generate_structured(prompt, RootCauseAnalysis)
            return {
                "root_cause_analysis": result.value,
                "retry_count": result.metadata.retry_count
            }
        except Exception as e:
            return {"error": f"RootCauseAnalysis Node Error: {str(e)}"}
            
    return detect_root_cause
