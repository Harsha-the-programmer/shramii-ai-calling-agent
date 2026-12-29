"""Agent 3: decides what happens to each visit. Plain rules, no AI model."""
from langsmith import traceable

from app import mongo, postgres
from app.models import Decision


def decide(state):
    """Apply the rules from top to bottom. The first rule that matches wins."""
    visit, outcome = state["visit"], state["outcome"]
    details = state.get("details") or {}
    intent = details.get("intent")

    def human(reason):
        # "keep" holds the slot, so the waiting list cannot take it.
        return Decision(status="needs_human", slot_action="keep", needs_human=True, reason=reason)

    if state.get("is_urgent"):
        return human("Possible danger reported, so a human must act now")
    if state.get("do_not_call"):
        return human("Customer asked not to be called, so a human must settle the visit without phoning")
    if outcome == "no_answer":
        return human("No answer after 2 tries, so the slot is held and no technician is sent yet")
    if outcome == "wrong_key":
        return human("Wrong key pressed twice, so the customer's choice is unknown")
    if state.get("model_error") and not state.get("question_unanswered"):
        return human("The AI model failed, so the customer's reply could not be read")
    if outcome == "cancel" or intent == "cancel":
        return Decision(status="cancelled", slot_action="release", needs_human=False,
                        reason="Customer cancelled, so the slot is free")
    if state.get("slot_problem"):
        return human(state["slot_problem"])
    if intent == "unclear" and not details.get("customer_question") and not state.get("chosen_slot"):
        return human("Customer's reply could not be understood")

    # From here the visit goes ahead. An open question still goes to a human.
    open_question = bool(state.get("question_unanswered"))
    extra = "; their question was not in the FAQ, so a human will answer it" if open_question else ""
    if state.get("chosen_slot"):
        return Decision(status="confirmed", slot_action="move", needs_human=open_question,
                        reason=f"Customer chose {state['chosen_slot']}, which is free{extra}")
    if outcome == "reschedule":
        if details.get("preferred_slot") == visit["slot"]:
            return Decision(status="confirmed", slot_action="keep", needs_human=open_question,
                            reason=f"Customer asked for {visit['slot']}, which they already have{extra}")
        return human("Customer wants another time but did not choose one")
    return Decision(status="confirmed", slot_action="keep", needs_human=open_question,
                    reason=f"Customer confirmed the {visit['slot']} visit{extra}")


def decision_agent(state, phone):
    """Graph node: make the decision, then save it."""
    visit = state["visit"]
    decision = decide(state)

    if decision.slot_action == "move":
        try:
            postgres.move_visit(visit["visit_id"], state["chosen_slot"], decision.reason)
            phone.say(f"Your visit is booked for tomorrow between {state['chosen_slot']}.")
        except postgres.SlotFullError:
            decision = Decision(status="needs_human", slot_action="keep", needs_human=True,
                                reason=f"{state['chosen_slot']} was taken by someone else a moment ago")
            phone.say("Sorry, that slot was just taken. A member of our team will help you.")
    elif decision.slot_action == "release":
        postgres.release_slot(visit["visit_id"], decision.reason)
        phone.say("Your visit is cancelled. Thank you for telling us.")
    elif decision.status == "confirmed":
        phone.say(f"Thank you. See you tomorrow between {visit['slot']}.")
    elif state["outcome"] in ("confirm", "reschedule") and not (
        state.get("is_urgent") or state.get("do_not_call") or state.get("model_error")
    ):
        phone.say("A member of our team will arrange this with you.")

    postgres.save_decision(visit["visit_id"], decision.status, decision.reason)
    mongo.log_decision(visit, "decision_agent", decision.status, decision.reason)
    return {"decision": decision.model_dump()}


@traceable(name="fill from waiting list")
def fill_from_waiting_list():
    """After all calls: give freed places to waiting customers, first come first served."""
    places = postgres.get_freed_places()
    results = []
    for waiting in postgres.get_waiting_customers():
        wanted = waiting["preferred_slot"]
        place = next((p for p in places if wanted in (None, p["slot"])), None)
        visit_id = None
        if place is None:
            reason = f"No freed place matches their preference ({wanted or 'any'})"
        else:
            places.remove(place)
            reason = f"Assigned, needs confirmation: {place['technician']} was freed at {place['slot']}"
            visit_id = postgres.assign_waiting_customer(waiting, place, reason)
            if visit_id is None:
                reason = f"{place['technician']} at {place['slot']} was taken a moment ago"

        decision = "needs_confirmation" if visit_id else "still waiting"
        mongo.log_decision({"visit_id": visit_id, "customer": waiting["customer"]}, "decision_agent", decision, reason)
        results.append({"customer": waiting["customer"], "result": decision, "reason": reason})
    return results
