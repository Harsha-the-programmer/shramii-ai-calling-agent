"""Calls to the AI model on Groq, with a speed limit and retries."""
import time
from collections import deque

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from app.config import GROQ_MODEL

CALLS_PER_MINUTE = 9     # Groq's free plan allows 10
MAX_RETRIES = 2          # the Groq library waits for the "retry-after" time


class ModelError(Exception):
    """The model call finally failed. The case must go to a human."""


class GroqLLM:
    def __init__(self, model_name=GROQ_MODEL):
        self.model_name = model_name
        self.call_count = 0
        self.recent_calls = deque()   # times of the calls in the last minute

    def ask(self, schema, system, user):
        """Ask the model one thing. The answer is an object of the given Pydantic class."""
        self._wait_for_turn()
        self.call_count += 1
        prompt = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{user}")])
        try:
            model = ChatGroq(
                model=self.model_name, temperature=0, reasoning_effort="low",
                max_tokens=1000, max_retries=MAX_RETRIES, timeout=30,
            )
            # strict=True makes Groq follow the JSON schema exactly.
            structured_model = model.with_structured_output(schema, method="json_schema", strict=True)
            return (prompt | structured_model).invoke({"system": system, "user": user})
        except Exception as error:
            raise ModelError(f"{type(error).__name__}: {error}") from error

    def _wait_for_turn(self):
        while self.recent_calls and time.monotonic() - self.recent_calls[0] > 60:
            self.recent_calls.popleft()
        if len(self.recent_calls) >= CALLS_PER_MINUTE:
            wait = 60 - (time.monotonic() - self.recent_calls.popleft())
            print(f"  [speed limit: waiting {wait:.0f} seconds]")
            time.sleep(max(wait, 0))
        self.recent_calls.append(time.monotonic())


class FakeLLM:
    """For unit tests only. It returns prepared answers and uses no quota."""

    model_name = "FAKE-LLM (not a real model)"

    def __init__(self, answers):
        self.answers = list(answers)
        self.call_count = 0

    def ask(self, schema, system, user):
        self.call_count += 1
        answer = self.answers.pop(0)
        print(f"  [{self.model_name}] {answer!r}")
        if isinstance(answer, Exception):
            raise answer
        return answer
