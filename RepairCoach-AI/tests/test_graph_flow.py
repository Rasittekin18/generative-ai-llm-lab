"""End-to-end LangGraph differential diagnosis tests with mocked structured LLM."""

from typing import Any

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from repair_coach.graph.nodes import DiagnosticServices
from repair_coach.graph.workflow import build_diagnostic_graph, create_sqlite_checkpointer
from repair_coach.rag.web_search import WebSearchHit
from repair_coach.schemas import (
    DeviceIntake,
    DiagnosticRoundDecision,
    DocumentRelevance,
    Hypothesis,
    RepairPlan,
    SafetyAssessment,
)


class ScriptedStructuredLLM:
    """Mock LLM supporting .with_structured_output(schema) with scripted responses."""

    def __init__(self, safety_risk: str = "low", can_diy: bool = True, max_ask_rounds: int = 1):
        self.safety_risk = safety_risk
        self.can_diy = can_diy
        self.max_ask_rounds = max_ask_rounds
        self.reason_calls = 0

    def with_structured_output(self, schema: type[Any]):
        def _invoke(_messages: Any) -> Any:
            if schema is DeviceIntake:
                return DeviceIntake(
                    device_type="Kombi",
                    brand="Vaillant",
                    model="ecoTEC",
                    error_code="F28",
                    symptoms=["Ateşleme yapmıyor", "Sıcak su yok"],
                )
            if schema is DocumentRelevance:
                return DocumentRelevance(is_relevant=True, reason="F28 kodu eşleşti.")
            if schema is SafetyAssessment:
                return SafetyAssessment(
                    risk_level=self.safety_risk,  # type: ignore[arg-type]
                    hazards=["Gaz kokusu"] if not self.can_diy else [],
                    can_proceed_diy=self.can_diy,
                    immediate_precautions=["Ana gaz vanasını kapatın"] if not self.can_diy else [],
                    rationale="Test güvenlik değerlendirmesi",
                )
            if schema is DiagnosticRoundDecision:
                self.reason_calls += 1
                if self.reason_calls <= self.max_ask_rounds:
                    return DiagnosticRoundDecision(
                        hypotheses=[
                            Hypothesis(
                                id="H1",
                                title="Gaz vanası kapalı veya gaz akışı yok",
                                probability=0.55,
                                reasoning="F28 en sık gaz kesintisinden çıkar.",
                                verification_hint="Ocak yanıyor mu kontrol et",
                                status="active",
                            ),
                            Hypothesis(
                                id="H2",
                                title="Yoğuşma tahliye sifonu tıkalı",
                                probability=0.45,
                                reasoning="Tıkanıklık ateşlemeyi kesebilir.",
                                verification_hint="Tahliye hortumunu kontrol et",
                                status="active",
                            ),
                        ],
                        action="ask_user",
                        next_question="Mutfaktaki ocak normal şekilde yanıyor mu?",
                        why_this_test="Bina/daire gaz kesintisi ile cihaz içi arızayı ayırır.",
                        suggested_answers=["Evet, ocak yanıyor", "Hayır, ocak da yanmıyor"],
                        safety_reminder="Gaz kokusu alırsanız kontrole devam etmeyin.",
                    )
                return DiagnosticRoundDecision(
                    hypotheses=[
                        Hypothesis(
                            id="H1",
                            title="Gaz vanası kapalı veya gaz akışı yok",
                            probability=0.0,
                            reasoning="Ocak yandığı için daire gazı var, elendi.",
                            verification_hint="Ocak kontrol edildi",
                            status="ruled_out",
                        ),
                        Hypothesis(
                            id="H2",
                            title="Yoğuşma tahliye sifonu tıkalı",
                            probability=0.90,
                            reasoning="Gaz akışı varken F28 drenaj tıkanıklığına işaret ediyor.",
                            verification_hint="Tahliye temizliği",
                            status="confirmed",
                        ),
                    ],
                    action="finalize",
                )
            if schema is RepairPlan:
                return RepairPlan(
                    root_cause="Yoğuşma tahliye sifonu tıkalı",
                    confidence=0.90,
                    diy_feasible=True,
                    difficulty="kolay",
                    estimated_cost_note="Temizlik ile maliyetsiz",
                    required_tools=[],
                    part_name_or_code="Yoğuşma sifonu",
                    step_by_step_steps=["Tahliye hortumundaki kıvrılmayı düzeltip temizleyin.", "Reset basın."],
                    when_to_call_pro=["Temizlik sonrası yine F28 verirse servis çağırın."],
                    technician_handoff_summary="Daire gaz akışı doğrulandı, F28 sonrası drenaj kontrol edildi.",
                )
            raise AssertionError(f"Beklenmeyen şema: {schema}")

        return RunnableLambda(_invoke)


def _fake_local_docs(_query: str) -> list[Document]:
    return [
        Document(
            page_content="F28 hatası gaz akışı kesintisi veya yoğuşma tıkanıklığı nedeniyle oluşur.",
            metadata={"source": "ornek_kombi_f28_kilavuzu.txt", "page": 1},
        )
    ]


def test_critical_safety_short_circuits_immediately():
    llm = ScriptedStructuredLLM(safety_risk="critical", can_diy=False)
    services = DiagnosticServices(llm=llm, local_docs_fn=_fake_local_docs)
    graph = build_diagnostic_graph(services, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "safety-test-1"}}

    graph.invoke({"user_problem": "Kombinin yanından gaz kokusu geliyor ve F28 yazıyor"}, config)
    snap = graph.get_state(config)

    assert snap.values["status"] == "escalated_safety"
    assert snap.values["repair_plan"]["diy_feasible"] is False
    assert llm.reason_calls == 0


def test_differential_diagnosis_interrupt_and_resume_flow():
    llm = ScriptedStructuredLLM(safety_risk="low", can_diy=True, max_ask_rounds=1)
    services = DiagnosticServices(llm=llm, local_docs_fn=_fake_local_docs)
    graph = build_diagnostic_graph(services, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "diy-test-1"}}

    graph.invoke({"user_problem": "Kombim F28 hatası veriyor", "max_turns": 5}, config)
    snap1 = graph.get_state(config)
    assert len(snap1.tasks) == 1
    assert snap1.tasks[0].interrupts[0].value["turn"] == 1

    # Resume with user's observation
    graph.invoke(Command(resume="Evet, ocak yanıyor"), config)
    snap2 = graph.get_state(config)

    assert snap2.values["status"] == "completed"
    assert snap2.values["turn_count"] == 1
    assert len(snap2.values["observations"]) == 1
    assert snap2.values["repair_plan"]["root_cause"] == "Yoğuşma tahliye sifonu tıkalı"
    # Verify ask_user_test node didn't duplicate reasoning unnecessarily: 1st round + 2nd round = 2 calls
    assert llm.reason_calls == 2


def test_max_turns_guard_prevents_infinite_loop():
    # LLM always tries to ask_user, but max_turns=2 must force finalize
    llm = ScriptedStructuredLLM(safety_risk="low", can_diy=True, max_ask_rounds=99)
    services = DiagnosticServices(
        llm=llm,
        local_docs_fn=lambda _q: [],
        web_search_fn=lambda _q, _k: [
            WebSearchHit(title="F28 Çözümü", url="https://example.com", snippet="Gaz vanasını kontrol edin")
        ],
    )
    graph = build_diagnostic_graph(services, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "loop-guard-1"}}

    graph.invoke({"user_problem": "F28 hatası", "max_turns": 2}, config)
    graph.invoke(Command(resume="Cevap 1"), config)
    graph.invoke(Command(resume="Cevap 2"), config)

    snap = graph.get_state(config)
    assert snap.values["status"] == "completed"
    assert snap.values["turn_count"] == 2
    assert snap.values["used_web_fallback"] is True


def test_sqlite_checkpointer_persistence_across_restarts(tmp_path):
    db_path = tmp_path / "checkpoints.db"
    config = {"configurable": {"thread_id": "sqlite-persist-1"}}

    # First graph instance starts and pauses on interrupt
    llm1 = ScriptedStructuredLLM(safety_risk="low", can_diy=True, max_ask_rounds=1)
    cp1 = create_sqlite_checkpointer(db_path)
    g1 = build_diagnostic_graph(DiagnosticServices(llm=llm1, local_docs_fn=_fake_local_docs), checkpointer=cp1)
    g1.invoke({"user_problem": "Kombim F28 hatası veriyor", "max_turns": 5}, config)
    cp1.conn.close()

    # Second graph instance simulates app restart and resumes from SQLite
    llm2 = ScriptedStructuredLLM(safety_risk="low", can_diy=True, max_ask_rounds=0)
    cp2 = create_sqlite_checkpointer(db_path)
    g2 = build_diagnostic_graph(DiagnosticServices(llm=llm2, local_docs_fn=_fake_local_docs), checkpointer=cp2)
    g2.invoke(Command(resume="Evet, ocak yanıyor"), config)
    snap = g2.get_state(config)
    cp2.conn.close()

    assert snap.values["status"] == "completed"
    assert snap.values["turn_count"] == 1
    assert snap.values["observations"][0]["answer"] == "Evet, ocak yanıyor"

