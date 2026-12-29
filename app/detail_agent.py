"""Agent 2: turns the customer's free text into JSON and agrees a time slot."""
from app import mongo, postgres
from app.calling_agent import handle_flags
from app.llm import ModelError
from app.models import SLOTS, SLOTS_BY_PART_OF_DAY, CustomerDetails
from app.safety import is_do_not_call, is_urgent

SYSTEM_PROMPT = """You read replies from customers of an appliance repair service in India.
Replies are in English, Hindi, or Hindi written in English letters.
Fill the JSON fields using only the customer's reply. If something is not said, use null. Never guess.
Tomorrow's slots: 9-11 (morning), 11-1 (late morning), 2-4 (afternoon), 4-6 (late afternoon).
A clear time goes to the slot that starts at or contains it: "4 baje" is 4-6, "10 am" is 9-11.
A loose time such as "after lunch, maybe" is vague: preferred_slot is null and is_vague is true.
Not mentioning a time is not vague."""


def detail_agent(state, phone, llm):
    visit = state["visit"]
    phone.say(
        "Please tell me the problem with the appliance, a landmark near your address, "
        "and the time slot you prefer: 9-11, 11-1, 2-4 or 4-6."
    )
    reply = phone.listen()
    if reply is None:
        return {"details": None}

    try:
        details, flags = understand(reply, state, phone, llm)
        if flags:
            return {"details": details and details.model_dump(), **flags}

        postgres.save_details(visit["visit_id"], details.problem, details.landmark)
        result = {"details": details.model_dump()}
        if details.intent == "cancel" or (details.intent == "unclear" and not details.is_vague):
            return result          # there is no time to talk about
        return {**result, **agree_slot(state, details, phone, llm)}
    except ModelError as error:
        mongo.log_decision(visit, "detail_agent", "model failed", str(error))
        phone.say("Sorry, I am having a technical problem. A member of our team will help you.")
        return {"model_error": str(error)}


def understand(reply, state, phone, llm):
    """Check the safety rules first, then ask the model. Returns (details, flags)."""
    visit = state["visit"]
    urgent, do_not_call = is_urgent(reply), is_do_not_call(reply)
    details = None
    if not urgent and not do_not_call:
        user = (
            f"The customer pressed: {state['outcome']}. Booked slot: {visit['slot']}.\n"
            f"Customer's reply: {reply}"
        )
        details = llm.ask(CustomerDetails, SYSTEM_PROMPT, user)
        mongo.log_decision(visit, "detail_agent", "extracted JSON", "Read by the model", details.model_dump())
        # The model can also notice danger that the word rules missed.
        urgent, do_not_call = details.is_urgent, details.do_not_call
    if urgent or do_not_call:
        return details, handle_flags(phone, visit, urgent, do_not_call)
    return details, {}


def agree_slot(state, details, phone, llm):
    """Find out if the customer needs a new slot, and agree on one that is free."""
    visit = state["visit"]
    wanted = details.preferred_slot

    if details.intent == "not_available":
        # The latest message wins: undo the confirmation and free the slot now.
        postgres.release_slot(visit["visit_id"], "Customer said they will not be home")
        phone.say(f"No problem. I have removed your {visit['slot']} visit.")
        options = [slot for slot in postgres.get_free_slots() if slot != visit["slot"]]
        return offer_slots(state, options, phone, llm)

    free = postgres.get_free_slots()
    if details.is_vague or (state["outcome"] == "reschedule" and wanted is None):
        if state["outcome"] == "confirm" and visit["slot"] not in free:
            free = sorted(free + [visit["slot"]], key=SLOTS.index)   # they may keep their own slot
        hinted = SLOTS_BY_PART_OF_DAY.get(details.part_of_day, SLOTS)
        options = [slot for slot in free if slot in hinted] or free
        return offer_slots(state, options, phone, llm)

    if wanted is None or wanted == visit["slot"]:
        return {}                                                    # keep the booked slot
    if wanted in free:
        return {"chosen_slot": wanted}

    phone.say(f"Sorry, {wanted} is already full.")
    nearest = sorted(free, key=lambda slot: abs(SLOTS.index(slot) - SLOTS.index(wanted)))
    return offer_slots(state, nearest, phone, llm)


def offer_slots(state, options, phone, llm):
    """Ask one clear question. If the answer is still unclear, a human takes over."""
    if not options:
        return {"slot_problem": "No free slot is left tomorrow"}
    choices = ", ".join(f"press {number} for {slot}" for number, slot in enumerate(options, 1))
    phone.say(f"These slots are free tomorrow: {choices}. Which one do you want?")
    reply = phone.listen()
    if reply is None:
        return {"slot_problem": "Customer did not choose a new slot"}

    answer = reply.strip()
    if answer in options:
        return {"chosen_slot": answer}
    if answer.isdecimal():
        if 1 <= int(answer) <= len(options):
            return {"chosen_slot": options[int(answer) - 1]}
        return {"slot_problem": f"Customer pressed {answer}, which was not offered"}

    details, flags = understand(reply, state, phone, llm)            # free text: use the model
    if flags:
        return flags
    if details.preferred_slot in options:
        return {"chosen_slot": details.preferred_slot}
    return {"slot_problem": "Customer's time is still unclear after one clear question"}
