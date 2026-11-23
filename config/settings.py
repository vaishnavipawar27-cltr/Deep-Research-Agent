import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "research_db")

def get_llm(temperature: float = 0.3) -> ChatGroq:
    """Standard LLM for Phase 1 and Phase 2."""
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY missing in .env file.")
    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=GROQ_API_KEY,
        temperature=temperature,
        max_tokens=4000,
    )

def get_llm_for_messages(messages: list[BaseMessage], temperature: float = 0.3) -> ChatGroq:
    """LLM for Phase 3 (Report Writer)."""
    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=GROQ_API_KEY,
        temperature=temperature,
        max_tokens=4000,
    )