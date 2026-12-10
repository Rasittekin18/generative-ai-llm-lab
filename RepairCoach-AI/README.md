# 🔧 RepairCoach AI — Diferansiyel Ev & Cihaz Tamir Koçu

<div align="center">

![Status](https://img.shields.io/badge/Status-Work%20in%20Progress%20%F0%9F%9A%A7-orange)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-HITL%20%26%20Checkpoints-purple)
![Gemini](https://img.shields.io/badge/Google%20Gemini-Free%20Tier%20%2B%20Vision-4285F4?logo=googlegemini&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Corrective%20RAG-green)
![Streamlit](https://img.shields.io/badge/Streamlit-Web%20UI-FF4B4B?logo=streamlit&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-teal)

> **🚧 GELİŞTİRİLME AŞAMASINDA (WORK IN PROGRESS):**  
> Bu proje aktif olarak geliştirilmektedir. Temel **LangGraph** diferansiyel teşhis döngüsü (`interrupt()` / `Command(resume=...)`), multimodal fotoğraf ön kabulü, güvenlik kilidi, **Corrective RAG** (`ChromaDB` + ücretsiz `DuckDuckGo` fallback), `SQLite` oturum kalıcılığı, Streamlit masaüstü başlatıcısı ve çevrimdışı test paketi çalışır durumdadır; gerçek cihaz kılavuzu veritabanı genişletmesi, parça kodu doğrulama ve MCP entegrasyonları geliştirilmeye devam etmektedir.

**Klasik chatbot'lar gibi tek seferde 10 maddelik genel tahmin vermek yerine; bir usta teknisyen gibi adım adım eleme testleri yaptıran, güvenlik risklerini kilitleyen ve ücretsiz Google Gemini API üzerinde çalışan etkileşimli arıza teşhis asistanı.**

</div>

---

## ✨ Temel Özellikler

- **🔄 Döngülü Diferansiyel Teşhis (`LangGraph HITL`):**
  - `intake_vision` → `retrieve_manuals` → `assess_safety` → `diagnostic_reasoning` ↔ `ask_user_test` akışı.
  - Her turda hipotez olasılıklarını günceller (`Pydantic v2`) ve kök nedeni izole etmek için kullanıcıya **tek bir güvenli fiziksel kontrol** sorar (`interrupt()` / `Command(resume=...)`).
- **🛡️ Güvenlik Kilidi (Safety Guardrail):**
  - Gaz kokusu, duman/yanık, yüksek voltaj, soğutucu gaz veya basınçlı kazan risklerini `SafetyAssessment` ile değerlendirir.
  - `high` veya `critical` risk tespit edildiğinde DIY adımlarını derhal durdurup acil önlemleri ve ustaya verilecek teknik özeti üretir.
- **📚 Corrective RAG + Sıfır Maliyetli Web Fallback:**
  - Yüklediğiniz `.pdf`, `.txt`, `.md` servis kılavuzlarını yerel `ChromaDB` içine indeksler ve `BatchDocumentRelevance` ile alaka puanlaması yapar.
  - Yerel kılavuzda eşleşme bulunamazsa API anahtarı gerektirmeyen **DuckDuckGo** aramasına düşer.
- **📸 Multimodal Ön Kabul & Otomatik Model Fallback:**
  - Hata ekranı veya cihaz etiketi fotoğrafı yüklenebilir (`gemini-3.5-flash-lite` / `gemini-3.5-flash`).
  - Ücretsiz katman yoğunluk/kota (`503` / `429`) durumlarında otomatik olarak yedek Gemini modellerine geçiş yapar.
- **💾 Kalıcı Oturum & Masaüstü Başlatıcı:**
  - Teşhis adımları `SqliteSaver` (`data/checkpoints.db`) ile saklanır.
  - Windows'ta terminal açmadan `RepairCoachAI_Uygulamayi_Ac.vbs` üzerinden doğrudan uygulama penceresi olarak açılabilir.

---

## 🏗️ Sistem Mimarisi

```mermaid
flowchart TD
    START(["Başla: Sorun Metni + Opsiyonel Fotoğraf"]) --> INTAKE["intake_vision (DeviceIntake - Pydantic)"]
    INTAKE --> RAG["retrieve_manuals (ChromaDB + Batch Grader + DuckDuckGo)"]
    RAG --> SAFETY{"assess_safety (Risk Kontrolü)"}
    SAFETY -- "High / Critical" --> ESCALATE["safety_escalation (Acil Uyarı + Servis Özeti)"]
    SAFETY -- "Low / Medium" --> REASON["diagnostic_reasoning (Hipotez Güncelleme)"]
    REASON -- "ask_user" --> ASK["ask_user_test (LangGraph interrupt)"]
    ASK -- "Command(resume=...)" --> REASON
    REASON -- "finalize / max_turns" --> PLAN["finalize_plan (Çözüm + Parça + Servis Özeti)"]
    ESCALATE --> END(["Bitir"])
    PLAN --> END
```

---

## 📂 Proje Yapısı

```text
RepairCoach-AI/
├── app.py                              # Streamlit web arayüzü
├── cli.py                              # Terminal (headless) arayüzü
├── launcher.pyw                        # Konsolsuz Windows uygulama başlatıcı
├── RepairCoachAI_Uygulamayi_Ac.vbs     # Çift tıklanabilir uygulama başlatıcı (önerilen)
├── RepairCoachAI_Baslat.bat            # Alternatif .bat başlatıcı
├── run_app.ps1                         # PowerShell kurulum & çalıştırma betiği
├── requirements.txt                    # Python bağımlılıkları
├── pyproject.toml                      # Paket ve pytest yapılandırması
├── .env.example                        # Ortam değişkenleri şablonu
├── .gitignore                          # .env, chroma_db, checkpoints.db hariç tutmaları
├── data/
│   └── sample_manuals/
│       └── ornek_kombi_f28_kilavuzu.txt # Hızlı test için örnek Türkçe kılavuz
├── repair_coach/
│   ├── config.py                       # Pydantic Settings yapılandırması
│   ├── llm.py                          # Gemini LLM, Vision, Embeddings ve fallback fabrikası
│   ├── schemas.py                      # Tüm Pydantic v2 yapılandırılmış çıktı şemaları
│   ├── engine.py                       # UI ve CLI tarafından paylaşılan orkestrasyon katmanı
│   ├── rag/
│   │   ├── ingestion.py                # PDF/TXT parçalama ve kalıcı ChromaDB indeksleme
│   │   ├── retriever.py                # Corrective RAG + toplu alaka puanlama
│   │   └── web_search.py               # API anahtarsız DuckDuckGo araması + HTML özetleyici
│   └── graph/
│       ├── state.py                    # DiagnosticState (TypedDict)
│       ├── prompts.py                  # Düğüm bazlı sistem promptları
│       ├── nodes.py                    # Bağımlılık enjeksiyonlu düğüm fonksiyonları
│       └── workflow.py                 # StateGraph + SqliteSaver derleyici
└── tests/
    ├── test_schemas.py                 # Şema ve ayar doğrulama testleri
    ├── test_ingestion.py               # Parçalama ve ChromaDB arama testleri (çevrimdışı)
    └── test_graph_flow.py              # Güvenlik kilidi, HITL interrupt/resume ve SQLite testleri
```

---

## 🚀 Kurulum ve Çalıştırma

> **Windows Yol Uzunluğu & OneDrive Notu:** Proje OneDrive içinde derin bir klasördeyse sanal ortamı (`venv`) `%LOCALAPPDATA%\RepairCoachAI\venv` altında tutmak hem Windows 260 karakter sınırını (`WinError 206`) hem de OneDrive senkronizasyon yükünü önler.

1. Sanal ortamı oluşturup bağımlılıkları yükleyin:
```powershell
cd RepairCoach-AI
py -3.12 -m venv "$env:LOCALAPPDATA\RepairCoachAI\venv"
& "$env:LOCALAPPDATA\RepairCoachAI\venv\Scripts\pip.exe" install -r requirements.txt
```

2. `.env` dosyasını oluşturup [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz aldığınız anahtarı ekleyin:
```powershell
copy .env.example .env
```

3. Uygulamayı başlatın:
- **Masaüstü Uygulaması Gibi (Windows):** `RepairCoachAI_Uygulamayi_Ac.vbs` dosyasına çift tıklayın.
- **PowerShell:** `.\run_app.ps1`
- **Terminal (CLI):**
```powershell
& "$env:LOCALAPPDATA\RepairCoachAI\venv\Scripts\python.exe" cli.py "Kombim F28 hatası veriyor, sıcak su gelmiyor"
```
- **Docker:**
```bash
docker compose up --build
```
*(Konteyner `http://127.0.0.1:8501` üzerinde başlar; `.env` ve `./data` hacimlerini otomatik kullanır.)*

---

## 🧪 Testler

Tüm testler sahte (mock) LLM ve deterministik hash embedding kullandığı için **API kotası harcamadan** çevrimdışı çalışır:
```powershell
& "$env:LOCALAPPDATA\RepairCoachAI\venv\Scripts\python.exe" -m pytest
```

---

## 🗺️ Geliştirme Yol Haritası (Roadmap)

- [x] Çok adımlı `LangGraph` diferansiyel teşhis döngüsü (`interrupt` / `Command(resume=...)`)
- [x] Güvenlik riski kısa devresi (`high` / `critical` durdurması)
- [x] `ChromaDB` yerel kılavuz RAG + toplu puanlama + ücretsiz `DuckDuckGo` fallback
- [x] Multimodal cihaz/hata fotoğrafı analizi ve otomatik Gemini model fallback
- [x] `SqliteSaver` kalıcı checkpoint & Windows konsolsuz masaüstü başlatıcı
- [ ] **MCP (Model Context Protocol)** ile yerel klasör/cihaz envanteri entegrasyonu
- [ ] Marka/model bazlı otomatik resmi servis kılavuzu PDF bulucu & önbellekleme
- [ ] Parça kodu doğrulama ve geçmiş tamir kayıtları üzerinden uzun dönemli hafıza
