"""Command line entry point. Example: python main.py demo"""
import argparse
import json

import psycopg
import uvicorn
from bson import json_util
from langchain_core.tracers.langchain import wait_for_all_tracers
from pymongo.errors import PyMongoError

from app import mongo, postgres
from app.config import PROJECT_FOLDER
from app.decision_agent import fill_from_waiting_list
from app.graph import run_call
from app.llm import GroqLLM
from app.phone import KeyboardPhone, Phone


def print_table(rows):
    """Print a list of dictionaries as a simple table."""
    if not rows:
        print("(no rows)")
        return
    columns = list(rows[0])
    widths = {c: max(len(c), *(len(str(row[c])) for row in rows)) for c in columns}
    print("  ".join(c.ljust(widths[c]) for c in columns))
    print("  ".join("-" * widths[c] for c in columns))
    for row in rows:
        print("  ".join(str(row[c]).ljust(widths[c]) for c in columns))


def reset(args=None):
    postgres.reset()
    mongo.reset()
    print("Reset done: the original mock data is back.")


def schedule(args=None):
    print("\nTomorrow's schedule by technician\n")
    print_table(postgres.get_tomorrow_schedule())
    print("\nWaiting list\n")
    print_table(postgres.get_waiting_list())


def human_cases(args=None):
    print("\nCases sent to a human\n")
    columns = ["visit_id", "customer", "priority", "do_not_phone", "reason"]
    print_table([{column: case[column] for column in columns} for case in mongo.get_human_cases()])


def make_call(visit, phone, llm, run_name):
    print(f"\n--- Visit {visit['visit_id']}: {visit['customer']}, {visit['appliance']}, {visit['slot']} ---")
    state = run_call(visit, phone, llm, run_name)
    print(f"  DECISION: {state['decision']['status']} - {state['decision']['reason']}")


def demo(args):
    """Reset, call all 10 customers with prepared replies, then fill the freed slots."""
    reset()
    llm = GroqLLM()
    replies = json.loads((PROJECT_FOLDER / "data" / "demo_calls.json").read_text(encoding="utf-8"))
    for visit in postgres.get_tomorrow_visits():
        make_call(visit, Phone(replies[str(visit["visit_id"])]), llm, f"demo call, visit {visit['visit_id']}")
    print("\nFilling freed slots from the waiting list\n")
    print_table(fill_from_waiting_list())
    schedule()
    human_cases()
    print(f"\nModel: {llm.model_name}. Model calls in this run: {llm.call_count}")


def call(args):
    """Call one customer. You type the replies."""
    visit = find_visit(args.visit)
    llm = GroqLLM()
    make_call(visit, KeyboardPhone(), llm, f"typed call, visit {args.visit}")
    print(f"\nModel: {llm.model_name}. Model calls in this run: {llm.call_count}")


def fail_demo(args):
    """Use a wrong model name ON PURPOSE, to show what happens when the model fails."""
    print("This failure is on purpose: the model name does not exist.")
    llm = GroqLLM(model_name="wrong-model-name-on-purpose")
    phone = Phone(["1", "The fridge is not cooling. I live near City Mall."])
    make_call(find_visit(args.visit), phone, llm, "FAILED ON PURPOSE: wrong model name")
    human_cases()


def document(args):
    """Show one saved MongoDB document."""
    saved = mongo.db.transcripts.find_one({"visit_id": args.visit}, sort=[("created_at", -1)])
    print(json_util.dumps(saved, indent=2, ensure_ascii=False))


def web(args):
    """Open the demo web page. Only this computer can reach it. Stop it with Ctrl+C."""
    from app.web import app
    print("Open http://127.0.0.1:8000 in your browser. Press Ctrl+C here to stop.")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


def find_visit(visit_id):
    for visit in postgres.get_tomorrow_visits():
        if visit["visit_id"] == visit_id:
            return visit
    raise SystemExit(f"Visit {visit_id} has no booked slot tomorrow. Try: python main.py reset")


COMMANDS = {
    "reset": reset, "demo": demo, "schedule": schedule, "human-cases": human_cases,
    "call": call, "web": web, "fail-demo": fail_demo, "document": document,
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Repair visit confirmation agent")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--visit", type=int, default=1, help="visit number, for call, fail-demo and document")
    args = parser.parse_args()
    try:
        COMMANDS[args.command](args)
    except (psycopg.OperationalError, PyMongoError) as error:
        raise SystemExit(f"Database problem. Is Docker running? Try: docker compose up -d --wait\n{error}")
    finally:
        wait_for_all_tracers()     # finish sending traces to LangSmith before we exit
