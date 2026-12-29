"""Routing, and whole calls through the graph with a FakeLLM (no quota used)."""
from langgraph.graph import END

from app import mongo, postgres
from app.graph import route_after_calling, route_after_decision, route_after_details, run_call
from app.llm import FakeLLM, ModelError
from app.models import CustomerDetails, FaqAnswer
from app.phone import Phone
from app.rag import find_answer


def details(**changes):
    values = dict(intent="confirm", appliance=None, problem=None, landmark=None, preferred_slot=None,
                  part_of_day=None, is_vague=False, is_urgent=False, do_not_call=False,
                  customer_question=None, language="english")
    return CustomerDetails(**{**values, **changes})


def test_route_after_calling():
    assert route_after_calling({"outcome": "confirm"}) == "detail_agent"
    assert route_after_calling({"outcome": "reschedule"}) == "detail_agent"
    for outcome in ("cancel", "no_answer", "wrong_key", "do_not_call"):
        assert route_after_calling({"outcome": outcome}) == "decision_agent"


def test_route_after_details():
    question = {"details": {"customer_question": "Price?"}}
    assert route_after_details(question) == "answer_question"
    assert route_after_details({**question, "is_urgent": True}) == "decision_agent"
    assert route_after_details({"details": None}) == "decision_agent"


def test_route_after_decision():
    assert route_after_decision({"decision": {"needs_human": True}}) == "human_handoff"
    assert route_after_decision({"decision": {"needs_human": False}}) == END


def test_model_failure_goes_to_human(visits):
    state = run_call(visits[1], Phone(["1", "Fridge is not cooling"]), FakeLLM([ModelError("Groq is down")]))
    assert state["decision"]["status"] == "needs_human"
    assert mongo.db.transcripts.find_one()["model_error"] == "Groq is down"
    assert len(mongo.get_human_cases()) == 1


def test_danger_needs_no_model(visits):
    llm = FakeLLM([])
    run_call(visits[1], Phone(["1", "There is a burning smell"]), llm)
    assert llm.call_count == 0
    assert mongo.get_human_cases()[0]["priority"] == "urgent"


def test_danger_in_the_second_reply_is_noticed(visits):
    llm = FakeLLM([details(is_vague=True, part_of_day="afternoon")])
    run_call(visits[1], Phone(["1", "after lunch maybe", "wait, I see smoke"]), llm)
    assert mongo.get_human_cases()[0]["priority"] == "urgent"


def test_do_not_call_blocks_the_next_call(visits):
    run_call(visits[1], Phone(["Do not call me again"]), FakeLLM([]))
    assert postgres.is_do_not_call(visits[1]["customer_id"])
    second_call = Phone(["1"])
    run_call(visits[1], second_call, FakeLLM([]))
    assert second_call.transcript == []


def test_customer_moves_to_a_free_slot(visits):
    llm = FakeLLM([details(intent="reschedule", preferred_slot="2-4")])
    run_call(visits[1], Phone(["3", "2-4 please"]), llm)
    assert {v["visit_id"]: v["slot"] for v in postgres.get_tomorrow_visits()}[1] == "2-4"


def test_vague_time_is_asked_about_even_if_intent_is_unclear(visits):
    """Found with a real reply: "Dopahar ke baad kabhi bhi aa jao shayad"."""
    llm = FakeLLM([details(intent="unclear", is_vague=True, part_of_day="afternoon", language="hinglish")])
    state = run_call(visits[1], Phone(["1", "Dopahar ke baad kabhi bhi aa jao shayad", "1"]), llm)
    assert state["chosen_slot"] == "2-4"
    assert state["decision"]["status"] == "confirmed"


def test_unrelated_question_does_not_reach_the_model():
    llm = FakeLLM([])
    assert find_answer("Who won the cricket match?", llm)[0] is None
    assert llm.call_count == 0


def test_invented_price_is_rejected():
    llm = FakeLLM([FaqAnswer(answer_found=True, answer="The visit charge is ₹999.")])
    assert find_answer("What is the visit charge?", llm)[0] is None
