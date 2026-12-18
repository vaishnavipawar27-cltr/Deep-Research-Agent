import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DATABASE_URL = "sqlite:///./research.db"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def get_llm(temperature: float = 0.3) -> ChatGroq:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY missing in .env file.")
    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=GROQ_API_KEY,
        temperature=temperature,
        max_tokens=4000,
    )