"""A simple web page for the demo. It uses the same agents as the command line.

The graph waits for the customer's reply, so each call runs in its own thread.
The page asks for the current state about twice a second. Only one call runs at a time.
"""
import json
from datetime import datetime, timezone
from queue import Empty, Queue
from threading import Lock, Thread

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app import mongo, postgres
from app.config import PROJECT_FOLDER
from app.decision_agent import fill_from_waiting_list
from app.graph import run_call
from app.llm import GroqLLM
from app.models import SLOTS
from app.phone import Phone

REPLY_TIMEOUT = 180     # seconds of silence before we treat it as "no answer"

app = FastAPI(title="Repair visit agent")


class WebPhone(Phone):
    """The replies come from the web page. The call waits here until one arrives."""

    def __init__(self):
        super().__init__([])
        self.incoming = Queue()
        self.is_waiting = False
        self.hung_up = False

    def get_reply(self):
        if self.hung_up:
            return None
        self.is_waiting = True
        try:
            return self.incoming.get(timeout=REPLY_TIMEOUT)
        except Empty:
            return None
        finally:
            self.is_waiting = False


class Session:
    """What the page shows about the current call."""

    def __init__(self):
        self.lock = Lock()
        self.busy = False
        self.clear()

    def clear(self):
        self.visit, self.phone, self.state, self.error = None, None, None, None
        self.llm = None
        self.started_at = datetime.now(timezone.utc)

    def start(self, work):
        """Run work() in a thread, but only if nothing else is running."""
        with self.lock:
            if self.busy:
                raise HTTPException(409, "A call is already running. Finish it or hang up first.")
            self.busy = True
            self.clear()
        Thread(target=self._run, args=[work], daemon=True).start()

    def _run(self, work):
        try:
            work()
        except Exception as error:
            self.error = f"{type(error).__name__}: {error}"
        finally:
            self.busy = False

    def make_call(self, visit, phone, llm):
        self.clear()
        self.visit, self.phone, self.llm = visit, phone, llm
        self.state = run_call(visit, phone, llm, f"web call, visit {visit['visit_id']}")


session = Session()


class CallRequest(BaseModel):
    visit_id: int


class ReplyRequest(BaseModel):
    text: str | None     # null means no answer


@app.get("/")
def page():
    return FileResponse(PROJECT_FOLDER / "web" / "index.html")


@app.get("/api/data")
def get_data():
    """Everything in the tables on the page."""
    human_cases = [
        {key: case[key] for key in ("visit_id", "customer", "priority", "do_not_phone", "reason")}
        for case in mongo.get_human_cases()
    ]
    return {
        "slots": SLOTS,
        "technicians": postgres.get_technician_names(),
        "visits": postgres.get_visit_overview(),
        "schedule": postgres.get_tomorrow_schedule(),
        "waiting_list": postgres.get_waiting_list(),
        "human_cases": human_cases,
    }


@app.get("/api/call")
def get_call():
    """The current call: conversation, agent steps, JSON and decision."""
    if session.visit is None:
        return {"busy": session.busy, "visit": None, "error": session.error}
    steps = mongo.db.decisions.find(
        {"visit_id": session.visit["visit_id"], "created_at": {"$gte": session.started_at}}, {"_id": 0}
    ).sort("created_at", 1)
    state = session.state or {}
    return {
        "busy": session.busy,
        "visit": session.visit,
        "messages": session.phone.transcript,
        "is_waiting": getattr(session.phone, "is_waiting", False),
        "steps": [{key: step[key] for key in ("agent", "decision", "reason", "data")} for step in steps],
        "decision": state.get("decision"),
        "model_calls": session.llm.call_count,
        "model": session.llm.model_name,
        "error": session.error,
    }


@app.post("/api/call")
def start_call(request: CallRequest):
    visit = {v["visit_id"]: v for v in postgres.get_tomorrow_visits()}.get(request.visit_id)
    if visit is None:
        raise HTTPException(404, "This visit has no booked slot. Reset the data to call again.")
    session.start(lambda: session.make_call(visit, WebPhone(), GroqLLM()))
    return {"ok": True}


@app.post("/api/reply")
def send_reply(request: ReplyRequest):
    if not getattr(session.phone, "is_waiting", False):
        raise HTTPException(409, "The system is not waiting for a reply.")
    text = (request.text or "").strip()
    session.phone.incoming.put(text or None)
    return {"ok": True}


@app.post("/api/hang-up")
def hang_up():
    """The customer hangs up: every later question gets no answer."""
    if isinstance(session.phone, WebPhone) and session.busy:
        session.phone.hung_up = True
        session.phone.incoming.put(None)
    return {"ok": True}


@app.post("/api/call-all")
def call_all():
    """The same as "python main.py demo": all 10 calls with prepared replies."""
    session.start(run_all_calls)
    return {"ok": True}


def run_all_calls():
    replies = json.loads((PROJECT_FOLDER / "data" / "demo_calls.json").read_text(encoding="utf-8"))
    postgres.reset()
    mongo.reset()
    llm = GroqLLM()
    for visit in postgres.get_tomorrow_visits():
        session.make_call(visit, Phone(replies[str(visit["visit_id"])]), llm)
    fill_from_waiting_list()


@app.post("/api/fill")
def fill():
    if session.busy:
        raise HTTPException(409, "Finish the call first.")
    freed = len(postgres.get_freed_places())
    return {"freed_places": freed, "results": fill_from_waiting_list()}


@app.post("/api/reset")
def reset():
    if session.busy:
        raise HTTPException(409, "Finish the call first, or hang up.")
    postgres.reset()
    mongo.reset()
    session.clear()
    return {"ok": True}
