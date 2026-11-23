"""MongoDB helpers: token usage logging + chat history."""

from datetime import datetime, timezone
from pymongo import MongoClient
from config.settings import MONGO_URI, MONGO_DB

# Connect to MongoDB
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

token_col = db["token_usage"]
history_col = db["chat_history"]

def log_token_usage(session_id: str, model: str, response) -> None:
    """Extract token usage from a LangChain response and insert into MongoDB."""
    usage = getattr(response, "response_metadata", {}).get("token_usage", {})
    if not usage:
        return
    token_col.insert_one({
        "session_id": session_id,
        "model": model,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
        "created_at": datetime.now(timezone.utc),
    })

def save_session(session_id: str, topic: str, brief: str,
                 sub_topics: list[str], findings: list[dict],
                 report: str) -> None:
    """Persist the full run as one MongoDB document."""
    history_col.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "session_id": session_id,
                "topic": topic,
                "brief": brief,
                "sub_topics": sub_topics,
                "findings": findings,
                "report": report,
                "updated_at": datetime.now(timezone.utc),
            },
            "$setOnInsert": {"created_at": datetime.now(timezone.utc)},
        },
        upsert=True,
    )

def get_session(session_id: str) -> dict | None:
    return history_col.find_one({"session_id": session_id}, {"_id": 0})

def get_token_summary(session_id: str) -> dict:
    """Aggregate total token usage for a session."""
    pipeline = [
        {"$match": {"session_id": session_id}},
        {"$group": {
            "_id": None,
            "total_prompt": {"$sum": "$prompt_tokens"},
            "total_completion": {"$sum": "$completion_tokens"},
            "total": {"$sum": "$total_tokens"},
            "calls": {"$sum": 1},
        }},
    ]
    result = list(token_col.aggregate(pipeline))
    if not result:
        return {"total_prompt": 0, "total_completion": 0, "total": 0, "calls": 0}
    r = result[0]
    return {
        "total_prompt": r["total_prompt"],
        "total_completion": r["total_completion"],
        "total": r["total"],
        "calls": r["calls"],
    }