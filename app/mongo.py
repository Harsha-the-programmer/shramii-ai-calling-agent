"""All MongoDB access goes through this file."""
from datetime import datetime, timezone

from pymongo import MongoClient

from app.config import MONGO_DATABASE, MONGO_URL

# transcripts:    what was said in each call, and the extracted JSON
# decisions:      what each agent decided, and why
# human_queue:    cases waiting for a person
COLLECTIONS = ["transcripts", "decisions", "human_queue"]

# This does not connect yet. PyMongo connects on the first real command.
client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
db = client[MONGO_DATABASE]


def reset():
    """Empty our three collections."""
    for name in COLLECTIONS:
        db[name].delete_many({})


def _save(collection, visit, fields):
    db[collection].insert_one({
        "visit_id": visit["visit_id"],
        "customer": visit["customer"],
        **fields,
        "created_at": datetime.now(timezone.utc),
    })


def log_decision(visit, agent, decision, reason, data=None):
    _save("decisions", visit, {"agent": agent, "decision": decision, "reason": reason, "data": data})


def save_transcript(visit, messages, state, model_name):
    decision = state.get("decision") or {}
    _save("transcripts", visit, {
        "messages": messages,
        "extracted": state.get("details"),
        "final_status": decision.get("status"),
        "sent_to_human": decision.get("needs_human"),
        "reason": decision.get("reason"),
        "model": model_name,
        "model_error": state.get("model_error"),
    })


def add_to_human_queue(visit, reason, urgent, do_not_phone):
    _save("human_queue", visit, {
        "reason": reason,
        "priority": "urgent" if urgent else "normal",
        "do_not_phone": do_not_phone,
        "state": "open",
    })


def get_human_cases():
    """Open cases for a person, urgent first."""
    cases = db.human_queue.find({"state": "open"}, {"_id": 0}).sort([("priority", -1), ("created_at", 1)])
    return list(cases)
