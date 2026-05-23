import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# We use the versatile Llama 3.3 70B model via Groq which natively supports tool calling and structured outputs
LLM_MODEL = "llama-3.3-70b-versatile"

def get_llm():
    """Initializes and returns the ChatGroq instance."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable is not set. Please set it in your .env file.")
        
    return ChatGroq(
        api_key=api_key,
        model=LLM_MODEL,
        temperature=0,  # We want deterministic responses, especially for structured outputs
        max_retries=2,
    )
