"""High-level orchestration facade shared by Streamlit UI and CLI."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import uuid

from langgraph.types import Command

from repair_coach.config import Settings, get_settings
from repair_coach.graph.nodes import DiagnosticServices
from repair_coach.graph.workflow import build_diagnostic_graph, create_sqlite_checkpointer
from repair_coach.llm import (
    create_fallback_llms,
    create_gemini_embeddings,
    create_gemini_llm,
    encode_image_as_data_url,
)
from repair_coach.rag.ingestion import (
    get_vectorstore,
    ingest_manual_files,
    ingest_sample_manuals_if_empty,
)
from repair_coach.rag.web_search import search_repair_web


@dataclass
class DiagnosticTurnResult:
    """Normalized outcome after starting or resuming a diagnostic graph run."""

    thread_id: str
    is_interrupted: bool
    interrupt_payload: dict[str, Any] | None
    state: dict[str, Any]


def _extract_pending_interrupt(graph: Any, config: dict[str, Any]) -> dict[str, Any] | None:
    """Inspect graph checkpoint state and return the active interrupt payload if paused."""
    snapshot = graph.get_state(config)
    for task in getattr(snapshot, "tasks", ()) or ():
        interrupts = getattr(task, "interrupts", ()) or ()
        if interrupts:
            val = getattr(interrupts[0], "value", None)
            if isinstance(val, dict):
                return val
            return {"question": str(val)}
    return None


def _build_runtime_settings(
    api_key_override: str | None = None,
    model_override: str | None = None,
) -> Settings:
    base = get_settings()
    updates: dict[str, Any] = {}
    if api_key_override and api_key_override.strip():
        updates["google_api_key"] = api_key_override.strip()
    if model_override and model_override.strip():
        updates["gemini_model"] = model_override.strip()
    if not updates:
        return base
    return base.model_copy(update=updates)


class RepairCoachEngine:
    """Facade wrapping RAG indexing, Gemini models, and LangGraph checkpoint execution."""

    def __init__(
        self,
        api_key_override: str | None = None,
        model_override: str | None = None,
    ) -> None:
        self.settings = _build_runtime_settings(
            api_key_override=api_key_override,
            model_override=model_override,
        )
        self.llm = create_gemini_llm(self.settings, temperature=0.0)
        self.fallback_llms = create_fallback_llms(
            self.settings,
            primary_model=self.settings.gemini_model,
            temperature=0.0,
        )
        self.embeddings = create_gemini_embeddings(self.settings)

        # Ensure bundled sample manuals are indexed on first run
        ingest_sample_manuals_if_empty(embeddings=self.embeddings, settings=self.settings)
        self.vectorstore = get_vectorstore(embeddings=self.embeddings, settings=self.settings)

        def local_docs_fn(query: str):
            return self.vectorstore.similarity_search(query, k=4)

        self.services = DiagnosticServices(
            llm=self.llm,
            fallback_llms=self.fallback_llms,
            local_docs_fn=local_docs_fn,
            web_search_fn=search_repair_web,
            max_web_results=self.settings.web_search_max_results,
        )
        self.checkpointer = create_sqlite_checkpointer(self.settings.checkpoint_db_path)
        self.graph = build_diagnostic_graph(
            services=self.services,
            checkpointer=self.checkpointer,
        )

    def add_manuals(self, file_paths: list[Path], device_hint: str = "") -> int:
        """Index user-uploaded PDF/TXT manuals into persistent ChromaDB."""
        return ingest_manual_files(
            file_paths=file_paths,
            embeddings=self.embeddings,
            settings=self.settings,
            device_hint=device_hint,
        )

    def start_diagnosis(
        self,
        user_problem: str,
        image_bytes: bytes | None = None,
        image_mime: str = "image/jpeg",
        thread_id: str | None = None,
    ) -> DiagnosticTurnResult:
        """Start a new differential diagnosis session."""
        tid = thread_id or f"diag-{uuid.uuid4().hex[:10]}"
        config = {"configurable": {"thread_id": tid}}

        image_data_url = (
            encode_image_as_data_url(image_bytes=image_bytes, mime_type=image_mime)
            if image_bytes
            else None
        )
        initial_state = {
            "user_problem": user_problem.strip(),
            "image_data_url": image_data_url,
            "max_turns": self.settings.max_diagnostic_turns,
            "turn_count": 0,
            "observations": [],
        }
        self.graph.invoke(initial_state, config)
        return self.get_turn_result(tid)

    def submit_observation(self, thread_id: str, answer: str) -> DiagnosticTurnResult:
        """Resume a paused graph session with the user's check answer."""
        config = {"configurable": {"thread_id": thread_id}}
        self.graph.invoke(Command(resume=answer.strip()), config)
        return self.get_turn_result(thread_id)

    def get_turn_result(self, thread_id: str) -> DiagnosticTurnResult:
        """Read current persisted state and pending interrupt (if any) for a thread."""
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self.graph.get_state(config)
        interrupt_payload = _extract_pending_interrupt(self.graph, config)
        state_values = dict(getattr(snapshot, "values", {}) or {})
        return DiagnosticTurnResult(
            thread_id=thread_id,
            is_interrupted=interrupt_payload is not None,
            interrupt_payload=interrupt_payload,
            state=state_values,
        )
