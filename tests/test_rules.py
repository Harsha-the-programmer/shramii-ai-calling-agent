"""The safety rules and the decision rules."""
import pytest

from app.decision_agent import decide
from app.safety import is_do_not_call, is_urgent

VISIT = {"visit_id": 1, "customer_id": 1, "customer": "Test", "slot": "9-11"}


@pytest.mark.parametrize("text", [
    "There is a burning smell", "I see smoke", "It is sparking", "I got a shock", "I smell gas",
    "AC se jalne ki smell aa rahi hai", "fridge se dhuan nikal raha hai",
    "जलने की बदबू आ रही है", "फ्रिज से धुआँ निकल रहा है", "धुआं आ रहा है",
])
def test_danger_is_noticed(text):
    assert is_urgent(text)


@pytest.mark.parametrize("text", [
    "The fridge is not cooling", "Kal 4 baje aana", "Main aage wali gali mein hoon", "आगे वाली गली में आइए",
])
def test_normal_replies_are_not_urgent(text):
    assert not is_urgent(text)


@pytest.mark.parametrize("text", [
    "Do not call me again", "Don’t call me", "stop calling me", "Mujhe dobara call mat karna",
    "मुझे फोन मत करना", "मुझे दोबारा कॉल मत करो",
])
def test_do_not_call_is_noticed(text):
    assert is_do_not_call(text)


def test_normal_reply_is_not_do_not_call():
    assert not is_do_not_call("Please call me when the technician arrives")


@pytest.mark.parametrize("state, status, slot_action, needs_human", [
    ({"outcome": "confirm"}, "confirmed", "keep", False),
    ({"outcome": "cancel"}, "cancelled", "release", False),
    ({"outcome": "no_answer"}, "needs_human", "keep", True),
    ({"outcome": "wrong_key"}, "needs_human", "keep", True),
    ({"outcome": "confirm", "is_urgent": True}, "needs_human", "keep", True),
    ({"outcome": "confirm", "do_not_call": True}, "needs_human", "keep", True),
    ({"outcome": "confirm", "model_error": "down"}, "needs_human", "keep", True),
    ({"outcome": "confirm", "question_unanswered": True}, "confirmed", "keep", True),
    ({"outcome": "confirm", "slot_problem": "unclear"}, "needs_human", "keep", True),
    ({"outcome": "reschedule", "chosen_slot": "2-4"}, "confirmed", "move", False),
    ({"outcome": "reschedule"}, "needs_human", "keep", True),
    ({"outcome": "confirm", "details": {"intent": "cancel"}}, "cancelled", "release", False),
])
def test_decision_rules(state, status, slot_action, needs_human):
    decision = decide({"visit": VISIT, **state})
    assert (decision.status, decision.slot_action, decision.needs_human) == (status, slot_action, needs_human)
    assert decision.reason and "\n" not in decision.reason
