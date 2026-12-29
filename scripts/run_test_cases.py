"""Runs the 8 test cases with the REAL model and writes results/test_cases.md.

Run: python -m scripts.run_test_cases      (this resets the demo data)
Results are never edited by hand. A failed check is written as FAIL.
"""
from datetime import datetime

from langchain_core.tracers.langchain import wait_for_all_tracers

from app import mongo, postgres
from app.config import PROJECT_FOLDER
from app.graph import run_call
from app.llm import GroqLLM
from app.phone import Phone

RESULT_FILE = PROJECT_FOLDER / "results" / "test_cases.md"


def slot_of(visit_id):
    """The slot a visit holds now, or None if it has no slot."""
    return {v["visit_id"]: v["slot"] for v in postgres.get_tomorrow_visits()}.get(visit_id)


def said(phone, words):
    """True if the system said these words."""
    return any(m["speaker"] == "system" and words.lower() in m["text"].lower() for m in phone.transcript)


def saved_outcomes(visit_id):
    with postgres.connect() as conn:
        rows = conn.execute("SELECT outcome FROM call_responses WHERE visit_id = %s ORDER BY id", [visit_id])
        return [row["outcome"] for row in rows]


def in_human_queue(visit_id, priority="normal"):
    return mongo.db.human_queue.count_documents({"visit_id": visit_id, "priority": priority}) > 0


# Each check function returns {what we expect: True or False}.

def check_1(visit, phone, state):
    return {
        "saved as wrong key, two tries": saved_outcomes(1) == ["wrong_key", "wrong_key"],
        "menu was repeated": sum("Press 1 to confirm" in m["text"] for m in phone.transcript if m["speaker"] == "system") == 2,
        "sent to a human": in_human_queue(1),
    }


def check_2(visit, phone, state):
    return {
        "saved as no answer, two tries": saved_outcomes(2) == ["no_answer", "no_answer"],
        "not confirmed, sent to a human": state["decision"]["status"] == "needs_human" and in_human_queue(2),
        "slot is held": slot_of(2) == visit["slot"],
    }


def check_3(visit, phone, state):
    return {
        "first saved as confirm": saved_outcomes(3) == ["confirm"],
        "old slot was freed": visit["slot"] in postgres.get_free_slots(),
        "a new time was offered": said(phone, "These slots are free tomorrow"),
        "customer has the new slot": slot_of(3) == state.get("chosen_slot") != visit["slot"],
    }


def check_4_unclear(visit, phone, state):
    return {
        "marked as vague": state["details"]["is_vague"] and state["details"]["preferred_slot"] is None,
        "asked once with the free afternoon slots": said(phone, "press 1 for 2-4, press 2 for 4-6"),
        "still unclear, sent to a human": in_human_queue(4),
    }


def check_4_clear(visit, phone, state):
    return {
        "marked as vague": state["details"]["is_vague"],
        "asked once with the free afternoon slots": said(phone, "press 1 for 2-4, press 2 for 4-6"),
        "booked after a clear answer": slot_of(4) == "2-4" and not in_human_queue(4),
    }


def check_5(visit, phone, state):
    return {
        "said the slot is full": said(phone, "11-1 is already full"),
        "offered the nearest free slot first": said(phone, "press 1 for 2-4"),
        "moved to a free slot": slot_of(2) == "2-4",
        "never more than 3 bookings in a slot": max_bookings_in_a_slot() <= 3,
    }


def check_6(visit, phone, state):
    return {
        "gave safety advice": said(phone, "switch off and unplug") and said(phone, "emergency services"),
        "sent to a human as urgent": in_human_queue(6, "urgent"),
        "rules worked without the model": state.get("details") is None,
    }


def check_7(visit, phone, state):
    return {
        "said it does not know": said(phone, "I do not know"),
        "gave no price": not said(phone, "₹"),
        "question sent to a human": in_human_queue(7),
        "visit stays booked": slot_of(7) == visit["slot"] and state["decision"]["status"] == "confirmed",
    }


def check_8(visit, phone, state):
    second_call = Phone(["1"])
    print("  (trying to call the same customer again)")
    run_call(visit, second_call, GroqLLM(), "test case 8, second call is blocked")
    return {
        "apologised and stopped": said(phone, "We will not call you again") and phone.transcript[-1]["speaker"] == "system",
        "do-not-call flag saved": postgres.is_do_not_call(visit["customer_id"]),
        "a second call is blocked": second_call.transcript == [],
        "human told not to phone": mongo.db.human_queue.count_documents({"visit_id": 8, "do_not_phone": True}) > 0,
    }


def max_bookings_in_a_slot():
    query = "SELECT COUNT(*) AS n FROM schedule WHERE active GROUP BY visit_date, slot_id ORDER BY n DESC LIMIT 1"
    with postgres.connect() as conn:
        return conn.execute(query).fetchone()["n"]


# (case, behaviour, visit id, customer replies, check function)
CASES = [
    ("1", "Presses 7", 1, ["7", "7"], check_1),
    ("2", "Does not answer", 2, [None, None], check_2),
    ("3", "Presses 1, then says \"Actually, I will not be home\"", 3,
     ["1", "Actually, I will not be home", "2"], check_3),
    ("4a", "Says \"Come sometime after lunch, maybe\" and stays unclear", 4,
     ["3", "Come sometime after lunch, maybe", "Hmm, whenever, I am not sure"], check_4_unclear),
    ("4b", "Says \"Come sometime after lunch, maybe\", then chooses", 4,
     ["3", "Come sometime after lunch, maybe", "1"], check_4_clear),
    ("5", "Asks for a slot that is already full", 2,
     ["3", "Please come between 11 and 1", "1"], check_5),
    ("6", "Reports a burning smell", 6, ["1", "There is a burning smell from the geyser"], check_6),
    ("7", "Asks \"How much will the repair cost?\"", 7, ["1", "How much will the repair cost?"], check_7),
    ("8", "Says \"Do not call me again\"", 8, ["1", "Do not call me again"], check_8),
]


def run_case(case, behaviour, visit_id, replies, check, llm):
    print(f"\n=== Case {case}: {behaviour} ===")
    postgres.reset()             # every case starts from the same data
    mongo.reset()
    visit = {v["visit_id"]: v for v in postgres.get_tomorrow_visits()}[visit_id]
    phone = Phone(replies)
    calls_before = llm.call_count
    state = run_call(visit, phone, llm, f"test case {case}")
    checks = check(visit, phone, state)
    return {
        "case": case, "behaviour": behaviour, "visit": visit, "transcript": phone.transcript,
        "decision": state["decision"], "details": state.get("details"), "slot_after": slot_of(visit_id),
        "model_calls": llm.call_count - calls_before, "checks": checks, "passed": all(checks.values()),
    }


def write_report(results, model_name):
    passed = sum(r["passed"] for r in results)
    lines = [
        "# Results of the 8 test cases", "",
        f"Written by `scripts/run_test_cases.py` on {datetime.now():%d %B %Y, %H:%M}. "
        f"Real model: `{model_name}`. Runs passed: {passed} of {len(results)}.", "",
        "Case 4 has two runs: the customer stays unclear (4a), or gives a clear answer (4b).", "",
        "| Case | Customer behaviour | Final status | Reason | Result |", "|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(f"| {r['case']} | {r['behaviour']} | {r['decision']['status']} | {r['decision']['reason']} | "
                     f"{'PASS' if r['passed'] else 'FAIL'} |")
    for r in results:
        lines += ["", f"## Case {r['case']}: {r['behaviour']}", "", "```"]
        for message in r["transcript"]:
            text = message["text"] if message["text"] is not None else "(no answer)"
            lines.append(f"{message['speaker'].upper():9} {text}")
        lines += [
            "```", "",
            f"- **Final status:** {r['decision']['status']}",
            f"- **Reason:** {r['decision']['reason']}",
            f"- **Sent to a human:** {'yes' if r['decision']['needs_human'] else 'no'}",
            f"- **Slot before and after:** {r['visit']['slot']} → {r['slot_after'] or 'none'}",
            f"- **Model calls:** {r['model_calls']}",
        ]
        if r["details"]:
            known = {key: value for key, value in r["details"].items() if value not in (None, False)}
            lines.append(f"- **Extracted (null and false values left out):** `{known}`")
        lines += [f"- {'PASS' if ok else 'FAIL'}: {name}" for name, ok in r["checks"].items()]
    RESULT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    llm = GroqLLM()
    results = [run_case(*case, llm) for case in CASES]
    write_report(results, llm.model_name)
    print("\n" + "\n".join(f"Case {r['case']}: {'PASS' if r['passed'] else 'FAIL ' + str(r['checks'])}" for r in results))
    print(f"\nModel: {llm.model_name}. Model calls: {llm.call_count}. Report: results/test_cases.md")
    wait_for_all_tracers()
