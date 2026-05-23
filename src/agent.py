from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.state import AgentState
from src.nodes import (
    router_node,
    faq_node,
    qualification_node,
    escalation_node,
    summary_node
)

def route_by_intent(state: AgentState) -> Literal["faq_node", "qualification_node", "escalation_node", "summary_node"]:
    """Conditional routing based on the state updated by the router_node."""
    # If escalation flag is set anywhere, route to escalation
    if state.get("escalation_flag", False) and state.get("current_stage") != "escalation":
        # Note: if current_stage is already escalation, it means we are routing TO it intentionally
        pass
        
    stage = state.get("current_stage", "qualification")
    
    if stage == "faq":
        return "faq_node"
    elif stage == "escalation":
        return "escalation_node"
    elif stage == "end_conversation":
        return "summary_node"
    else:
        return "qualification_node"

def build_graph() -> StateGraph:
    """Builds and compiles the LangGraph StateGraph."""
    builder = StateGraph(AgentState)
    
    # Add nodes
    builder.add_node("router", router_node)
    builder.add_node("faq_node", faq_node)
    builder.add_node("qualification_node", qualification_node)
    builder.add_node("escalation_node", escalation_node)
    builder.add_node("summary_node", summary_node)
    
    # Define the flow
    builder.add_edge(START, "router")
    
    # Route based on intent
    builder.add_conditional_edges(
        "router", 
        route_by_intent,
        {
            "faq_node": "faq_node",
            "qualification_node": "qualification_node",
            "escalation_node": "escalation_node",
            "summary_node": "summary_node"
        }
    )
    
    # All functional nodes return to the user (END of graph pass)
    # The conversation loop will re-enter at START on the next human message
    builder.add_edge("faq_node", END)
    builder.add_edge("qualification_node", END)
    builder.add_edge("escalation_node", END)
    builder.add_edge("summary_node", END)
    
    # Compile with memory to persist state between turns
    memory = MemorySaver()
    app = builder.compile(checkpointer=memory)
    
    return app
