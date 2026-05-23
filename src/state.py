from typing import List
from langgraph.graph import MessagesState

class AgentState(MessagesState):
    """
    State for the Closira Agent.
    Inherits 'messages' from MessagesState, which automatically uses the 'add_messages' reducer.
    """
    current_stage: str
    lead_info: dict
    questions_asked: List[str]
    escalation_flag: bool
    escalation_reason: str
    sop_gaps: List[str]
