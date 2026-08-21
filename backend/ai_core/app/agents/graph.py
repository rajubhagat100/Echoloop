from langgraph.graph import StateGraph, START, END
from typing import Literal

from ai_core.app.agents.state import EchoLoopState
from ai_core.app.agents.nodes import (
    create_analyzer_node,
    create_root_cause_node,
    create_digital_twin_node,
    create_scenario_generator_node
)
from ai_core.app.llm.base import LLMProvider

def route_after_analysis(state: EchoLoopState) -> str:
    if state.get("error"):
        return END
    
    failure = state.get("failure_analysis")
    if not failure or not failure.failed:
        return END
        
    return "root_cause_analysis"

def build_graph(provider: LLMProvider):
    builder = StateGraph(EchoLoopState)
    
    # Add nodes
    builder.add_node("analyze_conversation", create_analyzer_node(provider))
    builder.add_node("root_cause_analysis", create_root_cause_node(provider))
    builder.add_node("generate_digital_twin", create_digital_twin_node(provider))
    builder.add_node("generate_adversarial_scenario", create_scenario_generator_node(provider))
    
    # Add edges
    builder.add_edge(START, "analyze_conversation")
    
    builder.add_conditional_edges(
        "analyze_conversation",
        route_after_analysis,
        {
            "root_cause_analysis": "root_cause_analysis",
            END: END
        }
    )
    
    builder.add_edge("root_cause_analysis", "generate_digital_twin")
    builder.add_edge("generate_digital_twin", "generate_adversarial_scenario")
    builder.add_edge("generate_adversarial_scenario", END)
    
    return builder.compile()
