"""Checks every line of data/finetune_samples.jsonl against the CustomerDetails model.

Run: python -m scripts.validate_jsonl
"""
import json

from app.config import PROJECT_FOLDER
from app.models import CustomerDetails

FILE = PROJECT_FOLDER / "data" / "finetune_samples.jsonl"

if __name__ == "__main__":
    lines = FILE.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        user, assistant = json.loads(line)["messages"][1:]
        answer = json.loads(assistant["content"])
        CustomerDetails.model_validate(answer, strict=True, extra="forbid")
        print(f"Line {number}: valid  [{answer['language']:8}] {user['content']}")
    assert len(lines) == 10, "There must be exactly 10 examples"
    print("All 10 examples are valid.")
