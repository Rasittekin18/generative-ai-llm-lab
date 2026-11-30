"""Streamlit product UI for RepairCoachAI."""

from pathlib import Path
import tempfile
from typing import Any

import streamlit as st

from repair_coach.config import get_settings
from repair_coach.engine import DiagnosticTurnResult, RepairCoachEngine
from repair_coach.llm import MissingAPIKeyError

st.set_page_config(
    page_title="RepairCoachAI — Diferansiyel Arıza Teşhis Koçu",
    page_icon="🔧",
    layout="wide",
)

SAMPLE_SCENARIOS = {
    "Kombi F28 Ateşleme Hatası": (
        "Yoğuşmalı kombim ekranda F28 hatası veriyor ve sıcak su gelmiyor. "
        "Reset tuşuna bir kez bastım ama tekrar aynı hataya düştü. Ortamda gaz kokusu yok."
    ),
    "Çamaşır Makinesi Sıkma Vurması": (
        "Çamaşır makinem sıkma programına geçince çok şiddetli vurma sesi çıkarıyor "
        "ve yerinden oynuyor. Makine 5 yıllık."
    ),
    "Acil Güvenlik Testi (Gaz Kokusu)": (
        "Kombinin yanından hafif gaz kokusu geliyor ve cihaz F28 hatası veriyor, kapağı açıp bakmalı mıyım?"
    ),
}


def _init_session_state() -> None:
    defaults: dict[str, Any] = {
        "thread_id": None,
        "last_result": None,
        "problem_draft": "",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _get_engine(api_key: str, model_name: str) -> RepairCoachEngine:
    cache_key = f"{api_key}::{model_name}"
    if st.session_state.get("engine_key") != cache_key or "engine_obj" not in st.session_state:
        st.session_state["engine_obj"] = RepairCoachEngine(
            api_key_override=api_key or None,
            model_override=model_name,
        )
        st.session_state["engine_key"] = cache_key
    return st.session_state["engine_obj"]


def _render_hypotheses(hypotheses: list[dict[str, Any]]) -> None:
    st.subheader("Olası Kök Nedenler (Diferansiyel Sıralama)")
    if not hypotheses:
        st.info("Henüz hipotez oluşturulmadı.")
        return

    for h in hypotheses:
        prob = float(h.get("probability", 0.0))
        status = h.get("status", "active")
        badge = {"active": "Aktif", "confirmed": "Doğrulandı", "ruled_out": "Elendi"}.get(
            status, status
        )
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**[{h.get('id', '?')}] {h.get('title', '')}** · `{badge}`")
            st.caption(h.get("reasoning", ""))
        with col2:
            st.metric("Olasılık", f"%{round(prob * 100)}")
        st.progress(min(max(prob, 0.0), 1.0))


def _render_intake_and_sources(state: dict[str, Any]) -> None:
    intake = state.get("device_intake", {})
    sources = state.get("sources", [])
    used_web = state.get("used_web_fallback", False)

    with st.expander("Cihaz Tanımlama & Bilgi Kaynakları (Corrective RAG)", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Cihaz", intake.get("device_type", "-"))
        c2.metric("Marka", intake.get("brand", "-"))
        c3.metric("Model", intake.get("model", "-"))
        c4.metric("Hata Kodu", intake.get("error_code") or "Yok")

        if intake.get("visual_observations"):
            st.info(f"**Görsel Analiz:** {intake['visual_observations']}")

        mode_label = (
            "Web Araması Devreye Alındı (DuckDuckGo Fallback)"
            if used_web
            else "Yerel Servis Kılavuzu Kullanıldı (ChromaDB)"
        )
        st.caption(f"**RAG Kaynak Modu:** {mode_label}")
        if sources:
            st.markdown("**Kullanılan Kaynaklar:** " + " · ".join(f"`{s}`" for s in sources[:5]))


def _render_safety_banner(safety: dict[str, Any]) -> None:
    if not safety:
        return
    risk = safety.get("risk_level", "low")
    if risk in {"high", "critical"} or not safety.get("can_proceed_diy", True):
        st.error(
            f"**YÜKSEK GÜVENLİK RİSKİ ({risk.upper()}):** {safety.get('rationale', '')}"
        )
    elif risk == "medium":
        st.warning(f"**Güvenlik Notu (Orta Risk):** {safety.get('rationale', '')}")
    else:
        st.success(f"**Güvenlik Kontrolü Geçti ({risk}):** Temel görsel/harici kontroller güvenli.")


def _render_repair_plan(state: dict[str, Any]) -> None:
    plan = state.get("repair_plan", {})
    if not plan:
        return

    is_escalated = state.get("status") == "escalated_safety"
    if is_escalated:
        st.error("ACİL GÜVENLİK DURDURMASI — KENDİNİZ MÜDAHALE ETMEYİN")
    else:
        st.success("Teşhis Tamamlandı — Aksiyon Planı Hazır")

    c1, c2, c3 = st.columns(3)
    c1.metric("Kök Neden", plan.get("root_cause", "-"))
    c2.metric("Güven Skoru", f"%{round(float(plan.get('confidence', 0.0)) * 100)}")
    c3.metric(
        "DIY / Zorluk",
        f"{'Evet' if plan.get('diy_feasible') else 'Uzman Gerekir'} ({plan.get('difficulty', '-')})",
    )

    st.markdown(f"**Şüpheli Parça / Referans:** `{plan.get('part_name_or_code', 'Belirtilmedi')}`")
    st.markdown(f"**Kapsam / Maliyet Notu:** {plan.get('estimated_cost_note', '-')}")

    if plan.get("required_tools"):
        st.markdown("**Gerekli Aletler:** " + ", ".join(plan["required_tools"]))

    st.markdown("### Adım Adım Talimatlar")
    for idx, step in enumerate(plan.get("step_by_step_steps", []), start=1):
        st.markdown(f"{idx}. {step}")

    if plan.get("when_to_call_pro"):
        st.markdown("### Ne Zaman Yetkili Servis Çağırılmalı?")
        for item in plan["when_to_call_pro"]:
            st.markdown(f"- {item}")

    st.markdown("### Ustaya / Servise İletilecek Teknik Özet")
    st.code(plan.get("technician_handoff_summary", ""), language="text")


def main() -> None:
    _init_session_state()
    settings = get_settings()

    st.title("🔧 RepairCoachAI")
    st.caption(
        "LangGraph + Corrective RAG + Google Gemini ile Adım Adım Diferansiyel Ev & Cihaz Tamir Koçu"
    )

    with st.sidebar:
        st.header("Ayarlar & Kılavuzlar")
        api_key_input = st.text_input(
            "Google Gemini API Key (Ücretsiz)",
            value=settings.google_api_key if settings.google_api_key != "your_gemini_api_key_here" else "",
            type="password",
            help="Google AI Studio'dan ücretsiz alabilirsiniz: aistudio.google.com/apikey",
        )
        model_options = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-4-hydrogen"]
        default_idx = model_options.index(settings.gemini_model) if settings.gemini_model in model_options else 0
        model_choice = st.selectbox(
            "Gemini Modeli",
            options=model_options,
            index=default_idx,
        )

        st.divider()
        st.subheader("Cihaz Kılavuzu Ekle (PDF/TXT)")
        uploaded_manuals = st.file_uploader(
            "Kullanım/servis kılavuzu yükle",
            type=["pdf", "txt", "md"],
            accept_multiple_files=True,
        )
        device_hint = st.text_input("Cihaz etiketi (opsiyonel)", placeholder="ör. Vaillant ecoTEC")
        if st.button("Kılavuzları Vektör DB'ye Ekle", use_container_width=True):
            if not uploaded_manuals:
                st.warning("Önce en az bir PDF veya TXT dosyası seçin.")
            else:
                try:
                    engine = _get_engine(api_key_input, model_choice)
                    with tempfile.TemporaryDirectory() as tmpdir:
                        paths: list[Path] = []
                        for uf in uploaded_manuals:
                            target = Path(tmpdir) / uf.name
                            target.write_bytes(uf.getvalue())
                            paths.append(target)
                        added = engine.add_manuals(paths, device_hint=device_hint)
                    st.success(f"{added} parça ChromaDB'ye indekslendi.")
                except MissingAPIKeyError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"İndeksleme hatası: {exc}")

        st.divider()
        st.subheader("Hızlı Test Senaryoları")
        for label, text in SAMPLE_SCENARIOS.items():
            if st.button(label, use_container_width=True):
                st.session_state["problem_draft"] = text
                st.session_state["thread_id"] = None
                st.session_state["last_result"] = None
                st.rerun()

        if st.button("Yeni Teşhis Başlat", type="secondary", use_container_width=True):
            st.session_state["thread_id"] = None
            st.session_state["last_result"] = None
            st.session_state["problem_draft"] = ""
            st.rerun()

    result: DiagnosticTurnResult | None = st.session_state.get("last_result")

    if result is None:
        col_left, col_right = st.columns([2, 1])
        with col_left:
            problem_text = st.text_area(
                "Cihazdaki sorunu veya hata kodunu anlatın",
                value=st.session_state.get("problem_draft", ""),
                height=140,
                placeholder="Örn: Demirdöküm kombim F28 hatası veriyor, sıcak su akmıyor...",
            )
        with col_right:
            photo = st.file_uploader(
                "Hata ekranı / etiket fotoğrafı (opsiyonel)",
                type=["jpg", "jpeg", "png", "webp"],
            )
            if photo is not None:
                st.image(photo, caption="Yüklenen görsel", use_container_width=True)

        if st.button("Diferansiyel Teşhisi Başlat", type="primary", use_container_width=True):
            if not problem_text.strip():
                st.warning("Lütfen cihazdaki sorunu kısaca yazın.")
            else:
                try:
                    engine = _get_engine(api_key_input, model_choice)
                    img_bytes = photo.getvalue() if photo is not None else None
                    img_mime = photo.type if photo is not None and photo.type else "image/jpeg"
                    with st.spinner("Cihaz inceleniyor, kılavuzlar taranıyor ve güvenlik kontrolü yapılıyor..."):
                        res = engine.start_diagnosis(
                            user_problem=problem_text,
                            image_bytes=img_bytes,
                            image_mime=img_mime,
                        )
                    st.session_state["thread_id"] = res.thread_id
                    st.session_state["last_result"] = res
                    st.rerun()
                except MissingAPIKeyError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(f"Teşhis başlatılırken hata oluştu: {exc}")
        return

    state = result.state
    _render_safety_banner(state.get("safety", {}))
    _render_intake_and_sources(state)

    left_col, right_col = st.columns([1.15, 1.35])

    with left_col:
        _render_hypotheses(state.get("hypotheses", []))

        observations = state.get("observations", [])
        if observations:
            st.subheader("Yapılan Kontroller")
            for obs in observations:
                st.markdown(
                    f"**Tur {obs['turn']}:** {obs['question']}  \n"
                    f"↳ *Yanıtınız:* `{obs['answer']}`"
                )

    with right_col:
        if result.is_interrupted and result.interrupt_payload:
            payload = result.interrupt_payload
            st.subheader(f"Adım {payload.get('turn', 1)}: Fiziksel Kontrol")
            st.info(f"**Soru:** {payload.get('question', '')}")
            if payload.get("why_this_test"):
                st.caption(f"**Neden bu kontrol?** {payload['why_this_test']}")
            if payload.get("safety_reminder"):
                st.warning(f"**Güvenlik Hatırlatması:** {payload['safety_reminder']}")

            suggestions = payload.get("suggested_answers") or []
            if suggestions:
                st.markdown("**Hızlı Yanıt Seçenekleri:**")
                btn_cols = st.columns(len(suggestions))
                for idx, suggestion in enumerate(suggestions):
                    if btn_cols[idx].button(suggestion, key=f"quick_{payload.get('turn')}_{idx}", use_container_width=True):
                        try:
                            engine = _get_engine(api_key_input, model_choice)
                            with st.spinner("Yanıtınıza göre hipotezler güncelleniyor..."):
                                updated = engine.submit_observation(result.thread_id, suggestion)
                            st.session_state["last_result"] = updated
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Devam edilirken hata: {exc}")

            custom_answer = st.text_input(
                "Veya gözleminizi detaylı yazın:",
                key=f"custom_ans_{payload.get('turn', 1)}",
                placeholder="Örn: Ocak yanıyor, kombi vanası paralel ama resetten sonra yine F28 verdi.",
            )
            if st.button("Gözlemi Gönder", type="primary", use_container_width=True):
                if not custom_answer.strip():
                    st.warning("Lütfen bir yanıt seçin veya yazın.")
                else:
                    try:
                        engine = _get_engine(api_key_input, model_choice)
                        with st.spinner("Yanıtınıza göre hipotezler güncelleniyor..."):
                            updated = engine.submit_observation(result.thread_id, custom_answer)
                        st.session_state["last_result"] = updated
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Devam edilirken hata: {exc}")
        else:
            _render_repair_plan(state)


if __name__ == "__main__":
    main()
