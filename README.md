# Closira AI Customer Support Agent

An AI-powered customer support workflow designed for SMBs (Bloom Aesthetics Clinic). It handles inbound customer enquiries, answers FAQs from an SOP, qualifies leads, detects escalation triggers, and generates structured conversation summaries.

Built using **LangGraph**, **LangChain (Groq)**, and **Pydantic** for validated structured outputs.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    main.py (CLI Loop)                    │
│  User Input → LangGraph.stream() → AI Response → Print  │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│               LangGraph StateGraph                      │
│                                                         │
│  START → [Router] ──→ [FAQ Node]                        │
│                   ├──→ [Qualification Node]              │
│                   ├──→ [Escalation Node] → logs/         │
│                   └──→ [Summary Node]                    │
│                                                         │
│  State: messages, lead_info, escalation_flag, sop_gaps  │
│  Checkpointer: MemorySaver (persists across turns)      │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│           Groq API (llama-3.3-70b-versatile)            │
│  Every node calls LLM with Pydantic structured output   │
└─────────────────────────────────────────────────────────┘
```

## Prerequisites
- Python 3.10 or higher
- A Groq API Key (get one free at [console.groq.com](https://console.groq.com))

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/closira-assignment.git
   cd closira-assignment
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables:**
   ```bash
   cp .env.example .env
   # Edit .env and set GROQ_API_KEY=your_actual_api_key
   ```

## How to Run

```bash
python main.py
```

Type your messages as a customer. To end the session and generate the final summary, type `quit`, `exit`, or `bye`.

## Project Structure

```
closira-assignment/
├── src/
│   ├── __init__.py      # Package init
│   ├── config.py        # Groq LLM client initialisation
│   ├── state.py         # LangGraph AgentState definition
│   ├── schemas.py       # Pydantic models for structured LLM output
│   ├── prompts.py       # All system prompts (one per node)
│   ├── nodes.py         # Node functions (router, faq, qualification, escalation, summary)
│   ├── agent.py         # LangGraph StateGraph definition & compilation
│   ├── sop.py           # SOP text loader
│   └── logger.py        # Escalation event logger (writes to logs/)
├── sop_data/
│   └── bloom_aesthetics.txt   # The SOP data source
├── test_transcripts/          # 5 sample conversations (one per required scenario)
├── logs/                      # Auto-created; escalation events logged here
├── main.py                    # CLI entry point
├── prompt_design.md           # Prompt engineering documentation
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
└── .gitignore
```

## Key Features

| Feature | Implementation |
|---------|---------------|
| **Hallucination Prevention** | SOP-grounded FAQ node with `is_in_sop` Pydantic flag. Backend overrides answer if `False`. |
| **Sentiment Escalation** | Router node classifies sentiment as an enum. `angry`/`frustrated` → immediate handoff. |
| **Confidence Threshold** | Router outputs confidence float. Python checks `< 0.4` → forced escalation. |
| **SOP Gap Tracking** | Out-of-scope questions are logged. After >2 gaps, forced escalation per SOP rules. |
| **Structured Lead Qualification** | 3 predefined questions managed via stateful tracking. Answers extracted into structured fields. |
| **Escalation Logging** | All escalation events logged to `logs/escalations.log` with timestamp, reason, and trigger. |
| **Post-Escalation Blocking** | After handoff, CLI prevents further AI responses until the session ends. |

## Dependencies

| Package | Purpose |
|---------|---------|
| `langgraph` | Multi-node state graph orchestration |
| `langchain-groq` | Groq LLM integration via LangChain |
| `langchain-core` | Message types, prompt templates |
| `pydantic` | Structured output validation |
| `python-dotenv` | Environment variable loading |
| `rich` | Styled terminal output |

## Trade-offs and Known Limitations

- **Stateless Router:** The router classifies only the latest message. In long, complex conversations, it may not capture long-term context shifts. The `questions_asked` state mitigates this for qualification.
- **SOP Embedding vs. RAG:** The full SOP is embedded in the FAQ prompt. For larger SOPs (100+ pages), a RAG-based retrieval approach would be necessary. For this assignment's scope, direct embedding is more reliable and simpler.
- **Mock Handoff:** The escalation node prints a message and logs the event. In production, this would trigger a webhook to a CRM/helpdesk (e.g., Zendesk, Intercom).
- **Model Dependency:** We use Groq's `llama-3.3-70b-versatile`. Structured output reliability can vary across models; the 70B model handles it well. Smaller models may require fallback parsing.
