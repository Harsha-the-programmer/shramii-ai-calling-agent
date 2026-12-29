"""The web page's API, with a FakeLLM (no quota used)."""
import time

import pytest
from fastapi.testclient import TestClient

from app import web
from app.llm import FakeLLM


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(web, "GroqLLM", lambda: FakeLLM([]))
    return TestClient(web.app)


def wait_until(page, condition):
    for _ in range(100):
        call = page.get("/api/call").json()
        if condition(call):
            return call
        time.sleep(0.05)
    raise AssertionError("The call did not reach the expected state")


def reply(page, text):
    wait_until(page, lambda call: call.get("is_waiting"))
    assert page.post("/api/reply", json={"text": text}).status_code == 200


def test_urgent_call_on_the_page(page):
    page.post("/api/call", json={"visit_id": 6})
    reply(page, "1")
    wait_until(page, lambda call: call["is_waiting"] and len(call["messages"]) == 4)
    assert page.post("/api/call", json={"visit_id": 1}).status_code == 409     # one call at a time
    assert page.post("/api/reset").status_code == 409
    reply(page, "There is a burning smell")
    call = wait_until(page, lambda call: not call["busy"])
    assert call["decision"]["status"] == "needs_human"
    assert page.get("/api/data").json()["human_cases"][0]["priority"] == "urgent"


def test_hang_up_counts_as_no_answer(page):
    page.post("/api/call", json={"visit_id": 2})
    wait_until(page, lambda call: call.get("is_waiting"))
    page.post("/api/hang-up")
    call = wait_until(page, lambda call: not call["busy"])
    assert "No answer" in call["decision"]["reason"]


def test_fill_button_reports_what_happened(page):
    assert page.post("/api/fill").json()["freed_places"] == 0      # nothing cancelled yet
    page.post("/api/call", json={"visit_id": 7})
    reply(page, "2")                                               # frees Ravi at 2-4
    wait_until(page, lambda call: not call["busy"])
    result = page.post("/api/fill").json()
    assert result["freed_places"] == 1
    assert [r["customer"] for r in result["results"] if r["result"] == "needs_confirmation"] == ["Arjun Das"]
