"""Pydantic v2 structured schemas for the RepairCoachAI diagnostic pipeline."""

from typing import Literal
from pydantic import BaseModel, Field


class DeviceIntake(BaseModel):
    """Structured extraction of device metadata and symptoms from user text/photo."""

    device_type: str = Field(
        description="Cihaz türü (ör. Kombi, Çamaşır Makinesi, Bulaşık Makinesi, Klima, Araç)"
    )
    brand: str = Field(
        default="Bilinmiyor",
        description="Cihaz markası (ör. Vaillant, Demirdöküm, Bosch, Arçelik)",
    )
    model: str = Field(
        default="Bilinmiyor",
        description="Model veya seri bilgisi (varsa)",
    )
    error_code: str = Field(
        default="",
        description="Ekranda görünen hata kodu (ör. F28, E01, E18) veya yoksa boş string",
    )
    symptoms: list[str] = Field(
        default_factory=list,
        description="Kullanıcının tarif ettiği belirtiler listesi",
    )
    visual_observations: str = Field(
        default="",
        description="Yüklenen fotoğraftan tespit edilen görsel detaylar (etiket, LED, sızıntı, yanık vb.)",
    )


class DocumentRelevance(BaseModel):
    """Corrective RAG relevance grader output."""

    is_relevant: bool = Field(
        description="Bulunan doküman parçası kullanıcının cihazı/arızası ile doğrudan ilgili mi?"
    )
    reason: str = Field(
        description="İlgili olup olmama sebebinin 1 cümlelik açıklaması"
    )


class BatchDocumentRelevance(BaseModel):
    """Batch Corrective RAG relevance output for multiple retrieved chunks."""

    relevant_indices: list[int] = Field(
        default_factory=list,
        description="Kullanıcının cihazı/arızası ile ilgili olan dokümanların 0 tabanlı indeks listesi",
    )
    reason: str = Field(
        default="",
        description="Seçimin kısa gerekçesi",
    )


class SafetyAssessment(BaseModel):
    """Evaluates whether DIY inspection is safe or requires immediate professional intervention."""

    risk_level: Literal["low", "medium", "high", "critical"] = Field(
        description=(
            "Risk seviyesi: low/medium = güvenli görsel/temel kontrol; "
            "high/critical = gaz kokusu, yanık/duman, yüksek voltaj, soğutucu gaz, "
            "basınçlı kazan veya yapısal tehlike"
        )
    )
    hazards: list[str] = Field(
        default_factory=list,
        description="Tespit edilen somut tehlikeler",
    )
    can_proceed_diy: bool = Field(
        description="Kullanıcının güvenli şekilde temel teşhis adımlarına devam etmesi uygun mu?"
    )
    immediate_precautions: list[str] = Field(
        default_factory=list,
        description="Kullanıcının hemen alması gereken güvenlik önlemleri (sigorta/vana kapatma vb.)",
    )
    rationale: str = Field(
        description="Güvenlik kararının teknik gerekçesi"
    )


class Hypothesis(BaseModel):
    """A single candidate root-cause hypothesis tracked during differential diagnosis."""

    id: str = Field(description="Kısa benzersiz kimlik (ör. H1, H2, H3)")
    title: str = Field(description="Olası arıza nedeni")
    probability: float = Field(
        ge=0.0,
        le=1.0,
        description="Mevcut kanıtlara göre 0.0 - 1.0 arası olasılık ağırlığı",
    )
    reasoning: str = Field(description="Bu hipotezin neden olası veya elenmiş olduğunun gerekçesi")
    verification_hint: str = Field(description="Bu nedeni ayırt edecek fiziksel veya görsel kontrol")
    status: Literal["active", "ruled_out", "confirmed"] = Field(
        default="active",
        description="Hipotezin güncel durumu",
    )


class DiagnosticRoundDecision(BaseModel):
    """Output of a differential diagnosis reasoning step."""

    hypotheses: list[Hypothesis] = Field(
        min_length=1,
        description="Güncellenmiş arıza hipotezleri listesi (olasılık sırasına göre)",
    )
    action: Literal["ask_user", "finalize"] = Field(
        description=(
            "Kök neden yeterince netleştiyse veya kalan adımlar aynı sonuca çıkıyorsa 'finalize', "
            "hipotezleri elemek için kullanıcıdan 1 kontrol daha gerekiyorsa 'ask_user'"
        )
    )
    next_question: str = Field(
        default="",
        description="action='ask_user' ise kullanıcıya sorulacak tek, net, güvenli fiziksel kontrol sorusu",
    )
    why_this_test: str = Field(
        default="",
        description="Bu kontrolün hangi iki hipotezi birbirinden ayıracağının kısa açıklaması",
    )
    suggested_answers: list[str] = Field(
        default_factory=list,
        description="Kullanıcının hızlıca seçebileceği 2-4 kısa yanıt seçeneği",
    )
    safety_reminder: str = Field(
        default="",
        description="Bu kontrolü yaparken uyulacak kısa güvenlik hatırlatması",
    )


class RepairPlan(BaseModel):
    """Final actionable diagnosis, DIY plan, and technician handoff brief."""

    root_cause: str = Field(description="Tespit edilen en olası kök neden")
    confidence: float = Field(ge=0.0, le=1.0, description="Teşhis güven skoru (0.0 - 1.0)")
    diy_feasible: bool = Field(description="Kullanıcının kendisinin güvenli biçimde çözmesi mümkün mü?")
    difficulty: Literal["kolay", "orta", "zor", "uzman_gerektirir"] = Field(
        description="Müdahale zorluk seviyesi"
    )
    estimated_cost_note: str = Field(
        description="Tahmini parça/müdahale kapsamı notu (kesin fiyat uydurmadan genel seviye)"
    )
    required_tools: list[str] = Field(
        default_factory=list,
        description="Gerekli basit aletler (varsa)",
    )
    part_name_or_code: str = Field(
        default="Belirtilmedi",
        description="Şüpheli parça adı veya kılavuzdan çıkan parça kodu",
    )
    step_by_step_steps: list[str] = Field(
        default_factory=list,
        description="Güvenli adım adım çözüm veya hazırlık talimatları",
    )
    when_to_call_pro: list[str] = Field(
        default_factory=list,
        description="Hangi durumda hemen yetkili servis çağrılması gerektiği",
    )
    technician_handoff_summary: str = Field(
        description="Servis çağrılırsa ustaya doğrudan okunabilecek teknik arıza özeti (gereksiz parça değişimini önlemek için)"
    )
