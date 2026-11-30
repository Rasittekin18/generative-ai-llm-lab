"""LangGraph workflow assembly, conditional routing, and SQLite persistence."""

from pathlib import Path
import sqlite3
from typing import Literal

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from repair_coach.graph.nodes import (
    DiagnosticServices,
    ask_user_test_node,
    make_assess_safety_node,
    make_diagnostic_reasoning_node,
    make_finalize_plan_node,
    make_intake_vision_node,
    make_retrieve_manuals_node,
    safety_escalation_node,
)
from repair_coach.graph.state import DiagnosticState

NODE_INTAKE = "intake_vision"
NODE_RETRIEVE = "retrieve_manuals"
NODE_SAFETY = "assess_safety"
NODE_REASON = "diagnostic_reasoning"
NODE_ASK_USER = "ask_user_test"
NODE_FINALIZE = "finalize_plan"
NODE_ESCALATE = "safety_escalation"


def route_after_safety(state: DiagnosticState) -> Literal["safety_escalation", "diagnostic_reasoning"]:
    """Route high/critical risks immediately to safety escalation."""
    safety = state.get("safety", {})
    risk = safety.get("risk_level", "low")
    can_diy = safety.get("can_proceed_diy", True)
    if risk in {"high", "critical"} or not can_diy:
        return NODE_ESCALATE
    return NODE_REASON


def route_after_reasoning(state: DiagnosticState) -> Literal["ask_user_test", "finalize_plan"]:
    """Route either to a user check interrupt or directly to final repair plan."""
    if state.get("next_action") == "ask_user" and state.get("pending_question"):
        return NODE_ASK_USER
    return NODE_FINALIZE


def create_sqlite_checkpointer(db_path: Path) -> SqliteSaver:
    """Create a persistent SqliteSaver safe for Streamlit multi-rerun threads."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    return SqliteSaver(conn)


def build_diagnostic_graph(
    services: DiagnosticServices,
    checkpointer: BaseCheckpointSaver | None = None,
):
    """Compile the full interactive differential diagnosis LangGraph."""
    workflow = StateGraph(DiagnosticState)

    workflow.add_node(NODE_INTAKE, make_intake_vision_node(services))
    workflow.add_node(NODE_RETRIEVE, make_retrieve_manuals_node(services))
    workflow.add_node(NODE_SAFETY, make_assess_safety_node(services))
    workflow.add_node(NODE_REASON, make_diagnostic_reasoning_node(services))
    workflow.add_node(NODE_ASK_USER, ask_user_test_node)
    workflow.add_node(NODE_FINALIZE, make_finalize_plan_node(services))
    workflow.add_node(NODE_ESCALATE, safety_escalation_node)

    workflow.add_edge(START, NODE_INTAKE)
    workflow.add_edge(NODE_INTAKE, NODE_RETRIEVE)
    workflow.add_edge(NODE_RETRIEVE, NODE_SAFETY)

    workflow.add_conditional_edges(
        NODE_SAFETY,
        route_after_safety,
        {
            NODE_ESCALATE: NODE_ESCALATE,
            NODE_REASON: NODE_REASON,
        },
    )

    workflow.add_conditional_edges(
        NODE_REASON,
        route_after_reasoning,
        {
            NODE_ASK_USER: NODE_ASK_USER,
            NODE_FINALIZE: NODE_FINALIZE,
        },
    )

    workflow.add_edge(NODE_ASK_USER, NODE_REASON)
    workflow.add_edge(NODE_ESCALATE, END)
    workflow.add_edge(NODE_FINALIZE, END)

    cp = checkpointer if checkpointer is not None else InMemorySaver()
    return workflow.compile(checkpointer=cp)
