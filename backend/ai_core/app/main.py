import time
import uuid
from typing import Dict, Any

from ai_core.app.config import config
from ai_core.app.schemas.conversation import ConversationInput
from ai_core.app.schemas.result import EchoLoopResult, PipelineMetadata
from ai_core.app.llm.provider import get_provider
from ai_core.app.agents.graph import build_graph

def run_pipeline(input_data: Dict[str, Any]) -> EchoLoopResult:
    start_time = time.time()
    
    # Initialize provider
    try:
        if config.LLM_PROVIDER == "google":
            api_key = config.GOOGLE_API_KEY
        elif config.LLM_PROVIDER == "groq":
            api_key = config.GROQ_API_KEY
        else:
            api_key = config.OPENAI_API_KEY
        provider = get_provider(config.LLM_PROVIDER, config.GENERATOR_MODEL, api_key)
        graph = build_graph(provider)
    except Exception as e:
        return EchoLoopResult(
            status="failed",
            call_id=input_data.get("call_id", str(uuid.uuid4())),
            pipeline_metadata=PipelineMetadata(
                model=config.GENERATOR_MODEL,
                duration_ms=int((time.time() - start_time) * 1000),
                retry_count=0
            ),
            error=f"Initialization Error: {str(e)}"
        )
    
    # Parse input
    try:
        conversation_input = ConversationInput(**input_data)
    except Exception as e:
        return EchoLoopResult(
            status="failed",
            call_id=input_data.get("call_id", str(uuid.uuid4())),
            pipeline_metadata=PipelineMetadata(
                model=config.GENERATOR_MODEL,
                duration_ms=int((time.time() - start_time) * 1000),
                retry_count=0
            ),
            error=f"Input Validation Error: {str(e)}"
        )
    
    # Run graph
    initial_state = {
        "input": conversation_input,
        "failure_analysis": None,
        "root_cause_analysis": None,
        "digital_twin": None,
        "adversarial_scenario": None,
        "error": None,
        "retry_count": 0
    }
    
    try:
        final_state = graph.invoke(initial_state)
    except Exception as e:
        final_state = initial_state
        final_state["error"] = f"Pipeline Execution Error: {str(e)}"
    
    duration_ms = int((time.time() - start_time) * 1000)
    
    # Fetch mock metrics (could be extracted from provider in a real implementation)
    retry_count = final_state.get("retry_count", 0) 
    
    status = "completed"
    if final_state.get("error"):
        status = "failed"
    elif final_state.get("failure_analysis") and final_state["failure_analysis"].failed and not final_state.get("adversarial_scenario"):
        status = "partial"
    elif not final_state.get("failure_analysis") or not final_state["failure_analysis"].failed:
        status = "completed" # Completed successfully finding no failure
        
    return EchoLoopResult(
        status=status,
        call_id=conversation_input.call_id,
        failure_analysis=final_state.get("failure_analysis"),
        root_cause_analysis=final_state.get("root_cause_analysis"),
        digital_twin=final_state.get("digital_twin"),
        adversarial_scenario=final_state.get("adversarial_scenario"),
        pipeline_metadata=PipelineMetadata(
            model=config.GENERATOR_MODEL,
            duration_ms=duration_ms,
            retry_count=retry_count
        ),
        error=final_state.get("error")
    )

if __name__ == "__main__":
    import json
    # Simple test execution
    sample_input = {
        "call_id": "test_001",
        "transcript": "Agent: How can I help you? Customer: Where is my order? Agent: I don't know.",
        "expected_outcome": "Agent provides order status"
    }
    result = run_pipeline(sample_input)
    print(json.dumps(result.model_dump(), indent=2))
