"""LangGraph state definition for the interactive differential diagnosis workflow."""

from typing import Any, Literal, TypedDict


class ObservationRecord(TypedDict):
    """A single user-performed check and its observed outcome."""

    turn: int
    question: str
    answer: str
    why_this_test: str


class DiagnosticState(TypedDict, total=False):
    """Persistent graph state serialized cleanly by LangGraph checkpointers."""

    # Initial user inputs
    user_problem: str
    image_data_url: str | None

    # Structured intake & Corrective RAG context
    device_intake: dict[str, Any]
    local_excerpts: list[str]
    web_excerpts: list[str]
    sources: list[str]
    used_web_fallback: bool

    # Safety guardrail
    safety: dict[str, Any]

    # Differential diagnosis loop
    hypotheses: list[dict[str, Any]]
    observations: list[ObservationRecord]
    pending_question: str
    pending_why: str
    pending_suggestions: list[str]
    pending_safety_reminder: str
    next_action: Literal["ask_user", "finalize"]
    turn_count: int
    max_turns: int

    # Final output
    repair_plan: dict[str, Any]
    status: Literal["running", "waiting_user", "escalated_safety", "completed"]
