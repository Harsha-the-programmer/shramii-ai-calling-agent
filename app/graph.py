"""Connects the agents with LangGraph. One run of the graph is one customer call."""
from functools import partial

from langgraph.graph import END, START, StateGraph

from app import mongo
from app.calling_agent import calling_agent
from app.decision_agent import decision_agent
from app.detail_agent import detail_agent
from app.models import CallState
from app.rag import answer_question


# ---------- Routing: each function returns the name of the next node ----------

def route_after_calling(state):
    stopped = state.get("is_urgent") or state.get("do_not_call")
    if state["outcome"] in ("confirm", "reschedule") and not stopped:
        return "detail_agent"
    return "decision_agent"


def route_after_details(state):
    stopped = state.get("is_urgent") or state.get("do_not_call") or state.get("model_error")
    details = state.get("details") or {}
    if details.get("customer_question") and not stopped:
        return "answer_question"
    return "decision_agent"


def route_after_decision(state):
    return "human_handoff" if state["decision"]["needs_human"] else END


# ---------- Human handoff ----------

def human_handoff(state):
    """Graph node: put the case in the human review queue, with the reason."""
    mongo.add_to_human_queue(
        state["visit"],
        reason=state["decision"]["reason"],
        urgent=bool(state.get("is_urgent")),
        do_not_phone=bool(state.get("do_not_call")),
    )
    return {}


# ---------- The graph ----------

def build_graph(phone, llm):
    graph = StateGraph(CallState)
    graph.add_node("calling_agent", partial(calling_agent, phone=phone))
    graph.add_node("detail_agent", partial(detail_agent, phone=phone, llm=llm))
    graph.add_node("answer_question", partial(answer_question, phone=phone, llm=llm))
    graph.add_node("decision_agent", partial(decision_agent, phone=phone))
    graph.add_node("human_handoff", human_handoff)

    graph.add_edge(START, "calling_agent")
    graph.add_conditional_edges("calling_agent", route_after_calling, ["detail_agent", "decision_agent"])
    graph.add_conditional_edges("detail_agent", route_after_details, ["answer_question", "decision_agent"])
    graph.add_edge("answer_question", "decision_agent")
    graph.add_conditional_edges("decision_agent", route_after_decision, ["human_handoff", END])
    graph.add_edge("human_handoff", END)
    return graph.compile()


def run_call(visit, phone, llm, run_name="customer call"):
    """Run one call and save its transcript. LangSmith traces it if tracing is on."""
    config = {"run_name": run_name, "metadata": {"visit_id": visit["visit_id"], "model": llm.model_name}}
    state = build_graph(phone, llm).invoke({"visit": visit}, config)
    mongo.save_transcript(visit, phone.transcript, state, llm.model_name)
    return state
