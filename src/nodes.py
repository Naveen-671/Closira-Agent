from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from src.state import AgentState
from src.config import get_llm
from src.logger import log_escalation
from src.schemas import (
    RouterOutput,
    FAQResponse,
    QualificationExtraction,
    EscalationInfo,
    ConversationSummary,
)
from src.prompts import (
    ROUTER_PROMPT,
    FAQ_PROMPT,
    QUALIFICATION_PROMPT,
    ESCALATION_PROMPT,
    SUMMARY_PROMPT,
)

llm = get_llm()


def _get_latest_human_message(state: AgentState) -> HumanMessage | None:
    """Returns the most recent HumanMessage from the conversation history."""
    return next(
        (msg for msg in reversed(state["messages"]) if isinstance(msg, HumanMessage)),
        None,
    )


def router_node(state: AgentState) -> dict:
    """Classifies intent to decide routing and detects early escalation triggers.

    The router is the first node hit on every turn. It performs sentiment analysis
    and confidence scoring to catch escalation triggers BEFORE any other node
    processes the message. This is a deliberate safety-first design — angry
    customers or low-confidence queries are never accidentally answered by the
    FAQ or qualification nodes.
    """
    # If the conversation was already escalated, keep routing to escalation
    if state.get("escalation_flag", False):
        return {"current_stage": "escalation"}

    structured_llm = llm.with_structured_output(RouterOutput)

    latest_msg = _get_latest_human_message(state)
    if not latest_msg:
        return {"current_stage": "qualification"}

    messages = [
        SystemMessage(content=ROUTER_PROMPT),
        HumanMessage(content=latest_msg.content),
    ]

    result: RouterOutput = structured_llm.invoke(messages)

    # --- Escalation override logic (Python-side, not LLM-side) ---
    # These checks are intentionally done in code rather than in the prompt
    # because we need deterministic, auditable escalation behaviour.
    escalate = False
    reason = ""

    if result.sentiment in ["angry", "frustrated"]:
        escalate = True
        reason = f"Customer expressed {result.sentiment} sentiment."
    elif result.confidence < 0.4:
        escalate = True
        reason = "AI confidence too low to handle the query safely."
    elif result.intent == "escalation":
        escalate = True
        reason = "Customer explicitly requested a human agent."

    if escalate:
        return {
            "current_stage": "escalation",
            "escalation_flag": True,
            "escalation_reason": reason,
        }

    return {"current_stage": result.intent}


def faq_node(state: AgentState) -> dict:
    """Answers questions strictly based on the SOP.

    When the LLM determines a question is NOT answerable from the SOP
    (is_in_sop=False), this node:
      1. Logs the question as an SOP gap
      2. Offers the customer a connection to a human agent
      3. If >2 gaps have accumulated, forces a full escalation
    """
    structured_llm = llm.with_structured_output(FAQResponse)

    messages = [SystemMessage(content=FAQ_PROMPT)] + state["messages"]

    result: FAQResponse = structured_llm.invoke(messages)

    updates: dict = {}

    if not result.is_in_sop:
        # --- Out-of-scope handling ---
        latest_msg = _get_latest_human_message(state)
        question = latest_msg.content if latest_msg else "Unknown question"

        gaps = list(state.get("sop_gaps", []))
        gaps.append(question)
        updates["sop_gaps"] = gaps

        # Append a helpful message that offers escalation rather than just saying
        # "I don't know". The assignment explicitly requires this.
        updates["messages"] = [
            AIMessage(
                content=(
                    f"I'm sorry, I don't have information about that in our current resources. "
                    f"I'd be happy to connect you with a team member who can help with your "
                    f"query. Would you like me to transfer you?"
                )
            )
        ]

        # SOP escalation rule: >2 unanswered questions forces a full handoff
        if len(gaps) > 2:
            updates["escalation_flag"] = True
            updates["escalation_reason"] = (
                "More than 2 out-of-scope questions asked in a single conversation."
            )
    else:
        updates["messages"] = [AIMessage(content=result.answer)]

    return updates


def qualification_node(state: AgentState) -> dict:
    """Collects lead info by asking structured qualification questions.

    Manages a predefined set of 3 questions. The LLM is given the list of
    already-asked questions so it can pick the next one without repeating.
    Answers are extracted into structured fields in the state.
    """
    structured_llm = llm.with_structured_output(QualificationExtraction)

    questions_asked = list(state.get("questions_asked", []))

    sys_prompt = QUALIFICATION_PROMPT.format(
        questions_asked=", ".join(questions_asked) if questions_asked else "None"
    )

    messages = [SystemMessage(content=sys_prompt)] + state["messages"]

    result: QualificationExtraction = structured_llm.invoke(messages)

    updates: dict = {"messages": [AIMessage(content=result.response_to_user)]}

    if result.extracted_field and result.extracted_value:
        lead_info = dict(state.get("lead_info", {}))
        lead_info[result.extracted_field] = result.extracted_value
        updates["lead_info"] = lead_info

    if result.next_question and result.next_question not in questions_asked:
        questions_asked.append(result.next_question)
        updates["questions_asked"] = questions_asked

    return updates


def escalation_node(state: AgentState) -> dict:
    """Handles graceful handoff to a human agent.

    Generates an empathetic handoff message and logs the escalation event
    to `logs/escalations.log` for audit and tracking purposes.
    """
    structured_llm = llm.with_structured_output(EscalationInfo)

    reason = state.get("escalation_reason", "General escalation.")
    sys_prompt = ESCALATION_PROMPT.format(escalation_reason=reason)

    messages = [SystemMessage(content=sys_prompt)] + state["messages"]

    result: EscalationInfo = structured_llm.invoke(messages)

    # Log escalation to file for audit trail
    latest_msg = _get_latest_human_message(state)
    log_escalation(
        reason=reason,
        thread_id="session",  # main.py can override this
        customer_message=latest_msg.content if latest_msg else "",
    )

    return {
        "messages": [AIMessage(content=result.handoff_message)],
        "escalation_flag": True,
        "escalation_reason": reason,
    }


def summary_node(state: AgentState) -> dict:
    """Generates the final structured summary of the conversation.

    This node runs when the customer ends the session. It synthesises:
      - Customer intent
      - All collected qualification details
      - Any SOP gaps that were identified
      - Whether escalation occurred and why
      - A recommended next action for the human team
    """
    structured_llm = llm.with_structured_output(ConversationSummary)

    sys_prompt = SUMMARY_PROMPT.format(
        lead_info=state.get("lead_info", {}),
        sop_gaps=state.get("sop_gaps", []),
        escalation_flag=state.get("escalation_flag", False),
        escalation_reason=state.get("escalation_reason", ""),
    )

    messages = [SystemMessage(content=sys_prompt)] + state["messages"]

    result: ConversationSummary = structured_llm.invoke(messages)

    summary_text = (
        f"--- CONVERSATION SUMMARY ---\n"
        f"Customer Intent: {result.customer_intent}\n"
        f"Qualification Status: {result.qualification_status}\n"
        f"Key Details Collected: {result.key_details_collected}\n"
        f"SOP Gaps Identified: {result.sop_gaps_identified}\n"
        f"Escalation Occurred: {result.escalation_occurred} "
        f"(Reason: {result.escalation_reason})\n"
        f"Recommended Next Action: {result.recommended_next_action}\n"
        f"----------------------------"
    )

    return {"messages": [AIMessage(content=summary_text, name="supervisor")]}
