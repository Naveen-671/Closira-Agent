# Closira AI — Prompt Design & Architecture Document

## Table of Contents
1. [System Prompts (Full Text)](#1-system-prompts-full-text)
2. [Hallucination Prevention](#2-hallucination-prevention-approach)
3. [Confidence-Based Escalation Logic](#3-confidence-based-escalation-logic)
4. [Tone and Persona](#4-tone-and-persona)
5. [Architecture Flow](#5-architecture-flow)

---

## 1. System Prompts (Full Text)

Our application uses a multi-node architecture via **LangGraph**, where each stage has its own specialised system prompt and a strict **Pydantic** output schema. Below is the full text of every prompt used, along with the reasoning behind key design choices.

### 1.1 Router Node — `ROUTER_PROMPT`

```
You are the routing intelligence for an AI customer support assistant at Bloom Aesthetics Clinic.
Your job is to analyze the latest message from the customer and classify their intent, sentiment, and your confidence.

Rules:
1. 'faq': The user is asking a question about the business (e.g., pricing, hours, location, services).
2. 'qualification': The user is providing information about themselves, answering our questions, or just chatting.
3. 'escalation': The user explicitly asks for a human, a manager, or complains.
4. 'end_conversation': The user is saying goodbye or terminating the conversation.

Sentiment analysis is critical. If the user is 'angry' or 'frustrated', note it carefully.
If you are unsure of the intent, set confidence low (< 0.4).
```

**Pydantic Schema:**
```python
class RouterOutput(BaseModel):
    intent: Literal["faq", "qualification", "escalation", "end_conversation"]
    sentiment: Literal["positive", "neutral", "frustrated", "angry"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
```

**Design Reasoning:**
- By separating routing from answering, we keep each prompt small, focused, and less prone to confusion.
- The router evaluates **only** the latest human message — this prevents old messages from biasing the classification.
- The confidence score is a numeric float, not a vague string. This allows deterministic Python-side threshold checks (`< 0.4` triggers escalation) that are fully auditable and cannot be bypassed by the LLM.
- Sentiment is an enum, not free text. This makes downstream branching logic deterministic.

---

### 1.2 FAQ Node — `FAQ_PROMPT`

```
You are a helpful, professional, and friendly AI customer support assistant for Bloom Aesthetics Clinic.
Your role is to answer customer questions strictly using the provided Standard Operating Procedure (SOP).

=== SOP DATA ===
[Full SOP text is injected here at runtime from sop_data/bloom_aesthetics.txt]
================

CRITICAL INSTRUCTIONS (HALLUCINATION PREVENTION):
1. You MUST ONLY answer questions using the facts provided in the SOP above.
2. DO NOT make up prices, services, or policies that are not explicitly stated in the SOP.
3. If the user asks a question that CANNOT be answered using the SOP (e.g., a service not listed,
   medical advice), you must set 'is_in_sop' to False and politely explain that you don't have
   that information.
4. Maintain a professional and warm tone suitable for a premium aesthetics clinic.
```

**Pydantic Schema:**
```python
class FAQResponse(BaseModel):
    answer: str          # The response to send to the customer
    is_in_sop: bool      # Programmatic flag for gap detection
    sop_section_used: str # Which SOP section was referenced
```

**Design Reasoning:**
- The SOP text is **embedded directly** in the system prompt rather than retrieved via RAG. For a small, fixed SOP this is more reliable — there is no retrieval step that could miss relevant context.
- The `is_in_sop` boolean is the key hallucination prevention mechanism. It is **not** a suggestion — it is a structured output field that the Python backend reads programmatically. If `False`, the backend intercepts the response and offers to escalate to a human, regardless of what the LLM wrote in the `answer` field.
- The `sop_section_used` field adds explainability and traceability for debugging.

---

### 1.3 Qualification Node — `QUALIFICATION_PROMPT`

```
You are a polite AI assistant for Bloom Aesthetics Clinic gathering information from a potential customer.

We need to ask the following 3 questions to qualify the lead, one at a time:
1. "What type of treatment are you primarily interested in?" (maps to field 'treatment_interest')
2. "Have you had this type of treatment before?" (maps to field 'prior_experience')
3. "Are you looking to book an appointment in the next 1-2 weeks?" (maps to field 'timeline')

INSTRUCTIONS:
- Analyze the user's latest message and extract any answer they provided.
- Review the `questions_asked` so far.
- Determine the next question to ask from the list above.
- If they provided an answer, acknowledge it politely before asking the next question.
- Do not ask a question that has already been asked.
- Once all 3 questions are answered, thank them and do not ask any more questions.

Current state of questions asked:
{questions_asked}
```

**Pydantic Schema:**
```python
class QualificationExtraction(BaseModel):
    response_to_user: str
    extracted_field: Optional[str]
    extracted_value: Optional[str]
    next_question: Optional[str]
```

**Design Reasoning:**
- The prompt manages a **stateful list** (`questions_asked`) that is injected at runtime from the LangGraph state. This prevents the LLM from repeating questions.
- The extraction schema separates "what to say to the user" (`response_to_user`) from "what data to store" (`extracted_field` + `extracted_value`). This ensures the qualification data is structured and machine-readable, not buried in prose.
- Questions are asked **one at a time** to feel like a natural conversation, not a form. This is important for SMB customers who expect a personal touch.

---

### 1.4 Escalation Node — `ESCALATION_PROMPT`

```
You are an AI assistant for Bloom Aesthetics Clinic. The conversation is being escalated to a human agent.
Write a polite, empathetic handoff message to the customer.
Acknowledge their issue or request smoothly, and tell them a human team member will take over shortly.
Do NOT sound robotic. Be warm and reassuring.

Reason for escalation (for context): {escalation_reason}
```

**Pydantic Schema:**
```python
class EscalationInfo(BaseModel):
    handoff_message: str  # What to tell the customer
    reason: str           # Internal log entry
```

**Design Reasoning:**
- The escalation reason is provided as context so the LLM can tailor the handoff message (e.g., "I understand you're frustrated" vs. "Let me connect you with a specialist").
- The tone instruction ("warm and reassuring") is critical for SMBs where customer relationships are personal.
- After this node runs, the Python CLI **blocks further AI responses** — the customer can only type `quit` to see the summary. This prevents the awkward scenario of the AI continuing to chat after supposedly handing off.

---

### 1.5 Summary Node — `SUMMARY_PROMPT`

```
You are an AI supervisor generating a final summary of a customer interaction for Bloom Aesthetics Clinic.
Review the conversation history and the collected data, then provide a structured summary.

Collected Lead Info: {lead_info}
SOP Gaps Identified: {sop_gaps}
Escalated: {escalation_flag} (Reason: {escalation_reason})
```

**Pydantic Schema:**
```python
class ConversationSummary(BaseModel):
    customer_intent: str
    key_details_collected: dict
    qualification_status: Literal["qualified", "partially_qualified", "not_qualified"]
    sop_gaps_identified: list[str]
    escalation_occurred: bool
    escalation_reason: str
    recommended_next_action: str
```

**Design Reasoning:**
- The summary is generated by an LLM but **constrained by Pydantic** to always include every required field. This means the sales team always gets a complete, structured handoff — not a variable-quality paragraph.
- The `qualification_status` enum (`qualified`, `partially_qualified`, `not_qualified`) gives the sales team an instant triage signal.
- `recommended_next_action` is the most actionable field — it tells the human team exactly what to do next (e.g., "Confirm booking for 27th May").

---

## 2. Hallucination Prevention Approach

Hallucination prevention is implemented as a **defence-in-depth** strategy with three layers:

### Layer 1: Prompt Constraints
The `FAQ_PROMPT` explicitly forbids fabrication:
> *"DO NOT make up prices, services, or policies that are not explicitly stated in the SOP."*

### Layer 2: Structured Output Verification
The `FAQResponse` Pydantic model forces the LLM to return a `is_in_sop: bool` field. This is **not advisory** — the Python backend reads this flag and:
- If `True`: delivers the answer
- If `False`: **overrides** the answer with a standard "I don't have that information, would you like to speak to someone?" message and logs the question as an SOP gap

This means even if the LLM hallucinates in the `answer` field, the backend catches it via the `is_in_sop` flag.

### Layer 3: Temperature Control
`temperature=0` is used for all LLM calls. This minimises creative/random outputs and keeps responses deterministic and grounded.

### Layer 4: SOP Gap Accumulation
The state tracks how many times `is_in_sop` was `False`. If more than 2 unanswered questions accumulate in a single conversation, the Python backend triggers a **forced escalation** (per the SOP escalation rules). This prevents the AI from repeatedly saying "I don't know" without ever helping.

---

## 3. Confidence-Based Escalation Logic

Escalation is a **structural feature** of the application, not a textual suggestion. It is enforced by Python code that reads the structured output of the Router Node. This makes it deterministic and auditable.

### Trigger Matrix

| Trigger | Detection Method | Threshold | Code Location |
|---------|-----------------|-----------|---------------|
| Angry/frustrated sentiment | `RouterOutput.sentiment` enum | `angry` or `frustrated` | `router_node()` |
| Low AI confidence | `RouterOutput.confidence` float | `< 0.4` | `router_node()` |
| Explicit human request | `RouterOutput.intent` enum | `== "escalation"` | `router_node()` |
| Out-of-scope SOP gap (>2) | `FAQResponse.is_in_sop` bool | `len(sop_gaps) > 2` | `faq_node()` |
| Medical question | Caught by Router as low-confidence or by FAQ as out-of-scope | N/A | Multiple |
| Pricing negotiation | Caught by Router sentiment/intent | N/A | `router_node()` |

### Why Code-Side, Not Prompt-Side?
The escalation thresholds (confidence < 0.4, gap count > 2) are checked **in Python**, not in the prompt. This is intentional:
- LLMs are unreliable at self-assessment ("am I confident?")
- Code-side checks are deterministic, testable, and auditable
- Thresholds can be tuned without changing prompts

### Post-Escalation Behaviour
Once `escalation_flag = True`:
1. The CLI blocks the customer from continuing the conversation (they can only type `quit`)
2. The escalation event is logged to `logs/escalations.log` with a timestamp, thread ID, reason, and the triggering message
3. Typing `quit` generates the conversation summary as normal

---

## 4. Tone and Persona

The AI persona is defined as a **"helpful, professional, and friendly customer support assistant for Bloom Aesthetics Clinic."**

### Why This Persona Works for SMBs
- **Warm but professional:** SMB customers expect personal attention, not corporate jargon. The AI uses phrases like "Thank you for sharing that" and "We'd love to help" rather than "Your request has been logged."
- **Empathetic escalation:** The `ESCALATION_PROMPT` instructs: *"Do NOT sound robotic. Be warm and reassuring."* This is critical because an angry customer receiving a cold handoff message will feel dismissed.
- **Conversational qualification:** The qualification flow acknowledges each answer before asking the next question, mimicking a real receptionist rather than a web form.

### Tone Consistency
Each prompt independently defines the tone to maintain consistency:
- FAQ: "professional and warm tone suitable for a premium aesthetics clinic"
- Qualification: "polite AI assistant"
- Escalation: "warm and reassuring"

---

## 5. Architecture Flow

```
User Message → [Router Node] → Intent Classification (Pydantic)
                    ↓
        ┌──────────┼──────────┬────────────┐
        ↓          ↓          ↓            ↓
   [FAQ Node] [Qualification] [Escalation] [Summary]
        ↓          ↓          ↓            ↓
   Answer from   Ask next    Handoff +   Structured
   SOP only      question    Log event   JSON summary
        ↓          ↓          ↓            ↓
        └──────────┴──────────┴────────────┘
                    ↓
              Wait for next user message
              (MemorySaver persists state)
```

Each user message triggers **one pass** through the graph. The `MemorySaver` checkpointer maintains the full conversation state (messages, lead info, escalation flags, SOP gaps) across turns.
