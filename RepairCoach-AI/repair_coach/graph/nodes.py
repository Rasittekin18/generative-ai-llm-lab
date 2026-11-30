"""LangGraph node implementations with dependency injection for clean testing."""

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.types import interrupt

from repair_coach.graph.prompts import (
    DIAGNOSTIC_SYSTEM_PROMPT,
    FINAL_PLAN_SYSTEM_PROMPT,
    INTAKE_SYSTEM_PROMPT,
    SAFETY_SYSTEM_PROMPT,
)
from repair_coach.graph.state import DiagnosticState, ObservationRecord
from repair_coach.llm import build_multimodal_content, invoke_structured_with_fallback
from repair_coach.rag.retriever import retrieve_corrective_context
from repair_coach.rag.web_search import WebSearchHit, search_repair_web
from repair_coach.schemas import (
    DeviceIntake,
    DiagnosticRoundDecision,
    RepairPlan,
    SafetyAssessment,
)


@dataclass
class DiagnosticServices:
    """External dependencies injected into graph nodes."""

    llm: BaseChatModel
    fallback_llms: Sequence[BaseChatModel] = field(default_factory=tuple)
    local_docs_fn: Callable[[str], list[Document]] | None = None
    web_search_fn: Callable[[str, int], list[WebSearchHit]] = search_repair_web
    max_web_results: int = 4


def _format_context_block(state: DiagnosticState) -> str:
    local_excerpts = state.get("local_excerpts", [])
    web_excerpts = state.get("web_excerpts", [])
    sections: list[str] = []
    if local_excerpts:
        sections.append("### Yerel Kılavuz Kayıtları\n" + "\n\n".join(local_excerpts[:4]))
    if web_excerpts:
        sections.append("### Web / Servis Forumu Kayıtları\n" + "\n\n".join(web_excerpts[:4]))
    return "\n\n".join(sections) if sections else "Kılavuz veya web kaydı bulunamadı."


def _format_observations(observations: list[ObservationRecord]) -> str:
    if not observations:
        return "Henüz kullanıcı kontrolü yapılmadı."
    lines = []
    for obs in observations:
        lines.append(
            f"- Tur {obs['turn']} | Soru: {obs['question']} -> Kullanıcı Yanıtı: {obs['answer']}"
        )
    return "\n".join(lines)


def _format_hypotheses(hypotheses: list[dict[str, Any]]) -> str:
    if not hypotheses:
        return "Henüz hipotez oluşturulmadı."
    lines = []
    for h in hypotheses:
        lines.append(
            f"- [{h.get('id')}] {h.get('title')} "
            f"(Olasılık: {h.get('probability', 0):.0%}, Durum: {h.get('status')}): "
            f"{h.get('reasoning')}"
        )
    return "\n".join(lines)


def make_intake_vision_node(services: DiagnosticServices):
    """Extract structured device metadata and symptoms from text + optional photo."""

    def intake_vision(state: DiagnosticState) -> dict[str, Any]:
        prompt_text = (
            "Kullanıcı arıza bildirimi:\n"
            f"{state.get('user_problem', '').strip()}\n\n"
            "Varsa ekli fotoğraftaki tüm teknik detayları da inceleyerek cihaz bilgilerini çıkar."
        )
        content = build_multimodal_content(
            text=prompt_text,
            image_data_url=state.get("image_data_url"),
        )
        intake = invoke_structured_with_fallback(
            services.llm,
            DeviceIntake,
            [
                SystemMessage(content=INTAKE_SYSTEM_PROMPT),
                HumanMessage(content=content),
            ],
            fallback_llms=services.fallback_llms,
        )
        return {
            "device_intake": intake.model_dump(),
            "turn_count": state.get("turn_count", 0),
            "observations": state.get("observations", []),
            "status": "running",
        }

    return intake_vision


def make_retrieve_manuals_node(services: DiagnosticServices):
    """Run Corrective RAG against local manuals with DuckDuckGo fallback."""

    def retrieve_manuals(state: DiagnosticState) -> dict[str, Any]:
        intake = DeviceIntake(**state["device_intake"])
        bundle = retrieve_corrective_context(
            intake=intake,
            llm=services.llm,
            local_docs_fn=services.local_docs_fn,
            web_search_fn=services.web_search_fn,
            max_web_results=services.max_web_results,
            fallback_llms=services.fallback_llms,
        )
        return {
            "local_excerpts": bundle.local_excerpts,
            "web_excerpts": bundle.web_excerpts,
            "sources": bundle.sources,
            "used_web_fallback": bundle.used_web_fallback,
        }

    return retrieve_manuals


def make_assess_safety_node(services: DiagnosticServices):
    """Evaluate immediate physical safety hazards before any user checks."""

    def assess_safety(state: DiagnosticState) -> dict[str, Any]:
        intake = state.get("device_intake", {})
        context_block = _format_context_block(state)
        human_text = (
            f"Kullanıcı Bildirimi: {state.get('user_problem', '')}\n"
            f"Cihaz Özeti: {intake}\n\n"
            f"Teknik Bağlam:\n{context_block}"
        )
        assessment = invoke_structured_with_fallback(
            services.llm,
            SafetyAssessment,
            [
                SystemMessage(content=SAFETY_SYSTEM_PROMPT),
                HumanMessage(content=human_text),
            ],
            fallback_llms=services.fallback_llms,
        )
        return {"safety": assessment.model_dump()}

    return assess_safety


def make_diagnostic_reasoning_node(services: DiagnosticServices):
    """Generate or refine differential diagnosis hypotheses and decide next step."""

    def diagnostic_reasoning(state: DiagnosticState) -> dict[str, Any]:
        turn_count = state.get("turn_count", 0)
        max_turns = state.get("max_turns", 5)
        observations = state.get("observations", [])
        prior_hypotheses = state.get("hypotheses", [])

        intake = state.get("device_intake", {})
        context_block = _format_context_block(state)

        human_text = (
            f"Cihaz Bilgisi: {intake}\n"
            f"Kullanıcı Sorunu: {state.get('user_problem', '')}\n"
            f"Güvenlik Değerlendirmesi: {state.get('safety', {})}\n"
            f"Mevcut Tur: {turn_count} / {max_turns}\n\n"
            f"Önceki Hipotezler:\n{_format_hypotheses(prior_hypotheses)}\n\n"
            f"Kullanıcı Gözlemleri:\n{_format_observations(observations)}\n\n"
            f"Teknik Bağlam:\n{context_block}"
        )

        decision = invoke_structured_with_fallback(
            services.llm,
            DiagnosticRoundDecision,
            [
                SystemMessage(content=DIAGNOSTIC_SYSTEM_PROMPT),
                HumanMessage(content=human_text),
            ],
            fallback_llms=services.fallback_llms,
        )

        next_action = decision.action
        if turn_count >= max_turns or not decision.next_question.strip():
            next_action = "finalize"

        return {
            "hypotheses": [h.model_dump() for h in decision.hypotheses],
            "next_action": next_action,
            "pending_question": decision.next_question.strip(),
            "pending_why": decision.why_this_test.strip(),
            "pending_suggestions": decision.suggested_answers,
            "pending_safety_reminder": decision.safety_reminder.strip(),
            "status": "waiting_user" if next_action == "ask_user" else "running",
        }

    return diagnostic_reasoning


def ask_user_test_node(state: DiagnosticState) -> dict[str, Any]:
    """Pure HITL interrupt node: pauses for 1 user observation without re-calling LLM."""
    turn_number = state.get("turn_count", 0) + 1
    payload = {
        "turn": turn_number,
        "question": state.get("pending_question", ""),
        "why_this_test": state.get("pending_why", ""),
        "suggested_answers": state.get("pending_suggestions", []),
        "safety_reminder": state.get("pending_safety_reminder", ""),
        "hypotheses": state.get("hypotheses", []),
    }
    user_answer = interrupt(payload)
    answer_text = str(user_answer).strip() if user_answer is not None else "Yanıt verilmedi"

    observations = list(state.get("observations", []))
    observations.append(
        ObservationRecord(
            turn=turn_number,
            question=state.get("pending_question", ""),
            answer=answer_text,
            why_this_test=state.get("pending_why", ""),
        )
    )
    return {
        "observations": observations,
        "turn_count": turn_number,
        "status": "running",
    }


def make_finalize_plan_node(services: DiagnosticServices):
    """Synthesize final repair plan and technician handoff summary."""

    def finalize_plan(state: DiagnosticState) -> dict[str, Any]:
        human_text = (
            f"Cihaz Bilgisi: {state.get('device_intake', {})}\n"
            f"Kullanıcı Sorunu: {state.get('user_problem', '')}\n"
            f"Güvenlik Değerlendirmesi: {state.get('safety', {})}\n\n"
            f"Son Hipotezler:\n{_format_hypotheses(state.get('hypotheses', []))}\n\n"
            f"Toplanan Gözlemler:\n{_format_observations(state.get('observations', []))}\n\n"
            f"Teknik Bağlam:\n{_format_context_block(state)}"
        )
        plan = invoke_structured_with_fallback(
            services.llm,
            RepairPlan,
            [
                SystemMessage(content=FINAL_PLAN_SYSTEM_PROMPT),
                HumanMessage(content=human_text),
            ],
            fallback_llms=services.fallback_llms,
        )
        return {
            "repair_plan": plan.model_dump(),
            "status": "completed",
        }

    return finalize_plan


def safety_escalation_node(state: DiagnosticState) -> dict[str, Any]:
    """Deterministic safety stop node for high/critical hazards."""
    safety = state.get("safety", {})
    intake = state.get("device_intake", {})
    hazards = safety.get("hazards", [])
    precautions = safety.get("immediate_precautions", [])

    device_label = (
        f"{intake.get('brand', 'Bilinmeyen marka')} "
        f"{intake.get('model', '')} "
        f"{intake.get('device_type', 'Cihaz')}"
    ).strip()
    error_code = intake.get("error_code") or "Yok"
    hazard_text = ", ".join(hazards) if hazards else "Yüksek güvenlik riski"

    plan = RepairPlan(
        root_cause=f"Acil Güvenlik Durumu: {hazard_text}",
        confidence=0.95,
        diy_feasible=False,
        difficulty="uzman_gerektirir",
        estimated_cost_note="Öncelikle güvenlik ve yetkili teknik inceleme gerekir.",
        required_tools=[],
        part_name_or_code="Güvenlik sebebiyle kullanıcı müdahalesi durduruldu",
        step_by_step_steps=precautions
        or [
            "Cihazı ve ilgili elektrik sigortasını/gaz vanasını güvenli mesafeden kapatın.",
            "Ortamda gaz veya yanık kokusu varsa elektrik anahtarlarına dokunmadan ortamı havalandırın.",
            "Yetkili servisi veya acil durum hattını (Doğal gaz için 187) arayın.",
        ],
        when_to_call_pro=[
            "Derhal yetkili servis veya acil müdahale ekibi çağrılmalıdır.",
        ],
        technician_handoff_summary=(
            f"Cihaz: {device_label} | Hata Kodu: {error_code} | "
            f"Tespit Edilen Riskler: {hazard_text} | "
            f"Gerekçe: {safety.get('rationale', 'Kullanıcı müdahalesi güvenli değil.')}"
        ),
    )
    return {
        "repair_plan": plan.model_dump(),
        "status": "escalated_safety",
    }
