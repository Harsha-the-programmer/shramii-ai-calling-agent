"""The data shapes used by the agents."""
from typing import Literal, TypedDict

from pydantic import BaseModel, Field

# In time order. The position is used to find the "nearest" slot.
SLOTS = ["9-11", "11-1", "2-4", "4-6"]
SLOTS_BY_PART_OF_DAY = {"morning": ["9-11", "11-1"], "afternoon": ["2-4", "4-6"]}


class CustomerDetails(BaseModel):
    """What the model extracts from one customer reply. Unknown values are null."""

    intent: Literal["confirm", "cancel", "reschedule", "not_available", "unclear"] = Field(
        description="confirm: still wants the visit, or only gives details or asks a question. "
        "cancel: does not want the visit. reschedule: wants another time. "
        "not_available: says they will not be home. unclear: cannot be understood."
    )
    appliance: str | None = Field(description="Appliance named by the customer, in English")
    problem: str | None = Field(description="The fault, in short English")
    landmark: str | None = Field(description="Landmark near the address")
    preferred_slot: Literal["9-11", "11-1", "2-4", "4-6"] | None = Field(
        description="The slot that contains the time the customer clearly asked for"
    )
    part_of_day: Literal["morning", "afternoon"] | None = Field(
        description="Only if the customer hints at it, for example 'after lunch' is afternoon"
    )
    is_vague: bool = Field(description="True only if they talk about a time but it is not definite")
    is_urgent: bool = Field(description="True for danger: burning, smoke, sparks, shock, gas, fire")
    do_not_call: bool = Field(description="True if they ask us not to phone them again")
    customer_question: str | None = Field(
        description="A question about our service, prices or policies, in the customer's own words"
    )
    language: Literal["english", "hindi", "hinglish"] = Field(
        description="hindi: Devanagari script. hinglish: Hindi in English letters"
    )


class FaqAnswer(BaseModel):
    """The model must say whether the FAQ text really answers the question."""

    answer_found: bool = Field(description="True only if the entries directly answer the question")
    answer: str | None = Field(description="One or two short sentences, or null if not found")


class Decision(BaseModel):
    """The result of the decision rules."""

    status: str                # new status of the visit
    slot_action: Literal["keep", "release", "move"]
    needs_human: bool
    reason: str                # one line, for people to read


class CallState(TypedDict, total=False):
    """The graph state: a shared notebook that every node can read and add to."""

    visit: dict                # visit and customer data from PostgreSQL
    outcome: str               # confirm, cancel, reschedule, no_answer, wrong_key, do_not_call
    details: dict | None       # the extracted JSON
    chosen_slot: str | None    # the new slot the customer agreed to
    slot_problem: str | None   # why no slot could be agreed
    is_urgent: bool
    do_not_call: bool
    question_unanswered: bool
    model_error: str | None
    decision: dict
