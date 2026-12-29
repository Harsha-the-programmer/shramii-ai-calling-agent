"""All MongoDB access goes through this file."""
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
