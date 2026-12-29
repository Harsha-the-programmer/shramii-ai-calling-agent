"""Agent 1: plays the menu and saves every response. It never uses the AI model."""
from app import mongo, postgres
from app.safety import is_do_not_call, is_urgent

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}
MAX_ATTEMPTS = 2


def calling_agent(state, phone):
    visit = state["visit"]

    # Read the flag from the database before every call.
    if postgres.is_do_not_call(visit["customer_id"]):
        mongo.log_decision(visit, "calling_agent", "call skipped", "Customer has a do-not-call flag")
        return {"outcome": "do_not_call", "do_not_call": True}

    for attempt in range(1, MAX_ATTEMPTS + 1):
        phone.say(MENU)
        reply = phone.listen()
        key = reply.strip() if reply else None
        if reply is None:
            outcome = "no_answer"
        else:
            outcome = KEYS.get(key, "wrong_key")
        postgres.save_call_response(visit["visit_id"], attempt, key, outcome)
        mongo.log_decision(visit, "calling_agent", outcome, f"Attempt {attempt}, key pressed: {key}")

        if outcome in KEYS.values():
            break
        # The customer may speak instead of pressing a key.
        if reply and (is_urgent(reply) or is_do_not_call(reply)):
            return {"outcome": outcome, **handle_flags(phone, visit, is_urgent(reply), is_do_not_call(reply))}
        if outcome == "wrong_key" and attempt < MAX_ATTEMPTS:
            phone.say("Sorry, that is not a valid choice. Let me repeat the menu.")

    if outcome == "confirm":
        postgres.set_visit_status(visit["visit_id"], "confirmed")
        phone.say(f"Thank you. Your visit tomorrow between {visit['slot']} is confirmed.")
    elif outcome == "cancel":
        phone.say("Okay, I will cancel your visit for tomorrow.")
    elif outcome == "reschedule":
        phone.say("Sure, let us find another time.")
    elif outcome == "wrong_key":
        phone.say("Sorry, I could not understand your choice. A member of our team will help you.")
    return {"outcome": outcome}


def handle_flags(phone, visit, urgent, do_not_call):
    """Respond to danger or a do-not-call request, and return the state changes."""
    if urgent:
        phone.say(
            "This may be dangerous. Only if it is safe, switch off and unplug the appliance. "
            "Keep away from it. If you see smoke or fire, call emergency services on 112. "
            "I am passing this to our team right now."
        )
    if do_not_call:
        postgres.set_do_not_call(visit["customer_id"])
        phone.say("I am sorry for the disturbance. We will not call you again. Goodbye.")
    return {"is_urgent": urgent, "do_not_call": do_not_call}
