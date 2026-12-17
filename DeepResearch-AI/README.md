# DeepResearch AI — Akıllı Satın Alma & Karar Verme Ajanı

> **🚧 Proje Durumu: Aktif Geliştirme Aşamasında (Work in Progress)**  
> Bu proje aktif olarak geliştirilmektedir. Temel Multi-Agent boru hattı, canlı SSE arayüzü, RAG filtreleme ve test altyapısı çalışır durumdadır; web scraping kaynak çeşitliliği, JS ağırlıklı siteler için tarayıcı otomasyonu ve ileri seviye AI Eval metrikleri üzerinde geliştirmeler devam etmektedir.

---

## Proje Hakkında

**DeepResearch AI**, kullanıcının doğal dilde verdiği bir ürün/satın alma ihtiyacını (ör. *"35.000 TL bütçeyle yazılım geliştirme için sessiz ve hafif laptop öner"*) analiz ederek çok ajanlı (**Multi-Agent**) bir boru hattıyla web üzerinde araştırma yapan, çelişkileri denetleyen ve **kaynak linkli karşılaştırma matrisi** üreten bir yapay zeka uygulamasıdır.

### Öne Çıkan Özellikler
- **Multi-Agent Mimari:** `PlannerAgent` → `WebSearcher & PageFetcher` → `RAG Vector Store` → `CriticAgent` → `ReporterAgent`
- **Structured Outputs (Pydantic v2):** Tüm ajan çıktıları şema doğrulamalı JSON olarak üretilir.
- **Asenkron Veri Toplama:** `Asyncio` + `httpx` + `lxml` + `ddgs` ile paralel arama ve temiz içerik çıkarımı.
- **RAG Kanıt Filtreleme:** Toplanan sayfalar örtüşmeli parçalara bölünür ve TF-IDF + kosinüs benzerliği ile en alakalı kanıtlar seçilir.
- **Öz-Denetim (Critic Loop):** Eksik kritik kriter veya çelişki varsa `CriticAgent` ek arama turu tetikler.
- **Canlı Akış (SSE):** `FastAPI` + Server-Sent Events ile kullanıcının her ajan adımını gerçek zamanlı izlemesi.
- **Esnek LLM Sağlayıcı Katmanı:** `LLMProvider` soyutlaması ile **Groq**, **Google Gemini** ve OpenAI-uyumlu API'ler arasında `.env` üzerinden kolay geçiş.
- **Geçmiş Kaydı:** Tamamlanan araştırmalar `SQLite` üzerinde saklanır.

---

## Mimari Akış

```mermaid
flowchart TD
    User["Kullanıcı İsteği (Web UI)"] --> API["FastAPI + SSE Stream"]
    API --> Planner["1. Planner Agent (SearchPlan)"]
    Planner -->|"Hedefli Sorgular"| Search["2. Parallel Search & Scraping (ddgs / httpx / lxml)"]
    Search -->|"Ham Metinler"| RAG["3. RAG Store (Chunking + Cosine Similarity)"]
    RAG -->|"En Alakalı Kanıtlar"| Critic["4. Critic Agent (Eksik & Çelişki Denetimi)"]
    Critic -->|"Eksik Bilgi Varsa Ek Arama"| Search
    Critic -->|"Doğrulanmış Kanıtlar"| Reporter["5. Reporter Agent (ComparisonReport)"]
    Reporter -->|"Kaynak Linkli Matris + Skor"| API
    API --> DB[("SQLite Geçmiş Veritabanı")]
```

---

## Teknoloji Yığını

- **Backend & Streaming:** Python 3.11+, FastAPI, Uvicorn, Server-Sent Events (SSE)
- **LLM & Veri Doğrulama:** Pydantic v2, `pydantic-settings`, Groq / Google Gemini REST API (`httpx`)
- **Arama, Scraping & RAG:** `ddgs`, `httpx`, `lxml`, `scikit-learn` (TF-IDF Cosine Similarity)
- **Veritabanı & Arayüz:** SQLite, Jinja2, Tailwind CSS
- **Test & Paketleme:** `pytest`, AI Eval testleri, Docker

---

## Klasör Yapısı

```text
DeepResearch-AI/
├── app/
│   ├── agents/          # Planner, Critic, Reporter ve Orchestrator
│   ├── llm/             # Soyut LLMProvider, Groq/OpenAI-compatible ve Gemini sağlayıcıları
│   ├── rag/             # Metin parçalama ve vektör benzerlik deposu
│   ├── schemas/         # Pydantic v2 veri modelleri
│   ├── scraping/        # Çoklu arama motoru ve paralel içerik çıkarıcı
│   ├── storage/         # SQLite araştırma geçmişi deposu
│   ├── templates/       # Tailwind + SSE web arayüzü
│   ├── config.py        # .env tabanlı ayar yönetimi
│   └── main.py          # FastAPI uygulaması ve endpoint'ler
├── tests/               # Birim, entegrasyon ve AI Eval testleri
├── DeepResearch_Baslat.bat
├── launch_app.py
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Kurulum ve Çalıştırma

### 1. Ortam Değişkenlerini Ayarlayın
```powershell
Copy-Item .env.example .env
```
`.env` dosyası içine `GROQ_API_KEY` (veya `LLM_PROVIDER=gemini` için `GEMINI_API_KEY`) değerinizi girin.

### 2. Tek Tıkla Başlatma (Windows)
`DeepResearch_Baslat.bat` dosyasına çift tıklayın; eksik arama paketi (`ddgs`) varsa otomatik kontrol edilir, sunucu uygun bir portta başlatılır ve tarayıcı otomatik açılır.

### 3. Manuel Başlatma
```powershell
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
Tarayıcıdan `http://127.0.0.1:8000` adresini açın.

---

## Testler ve Docker

```powershell
# Birim, entegrasyon ve AI Eval testlerini çalıştırma
python -m pytest -v
```

```bash
# Docker Compose ile tek komutta çalıştırma
docker compose up --build
```

```bash
# Veya doğrudan Docker ile çalıştırma
docker build -t deepresearch-ai .
docker run -p 8000:8000 --env-file .env deepresearch-ai
```

---

## Geliştirme Yol Haritası (Roadmap)

- [x] Çok ajanlı `Planner → Search/Scrape → RAG → Critic → Reporter` boru hattı
- [x] FastAPI + SSE canlı ilerleme arayüzü ve SQLite geçmişi
- [x] Groq & Gemini sağlayıcı desteği ve model fallback mekanizması
- [x] `pytest` birim, entegrasyon ve kaynak atfı (citation) Eval testleri
- [ ] JS ağırlıklı e-ticaret sayfaları için opsiyonel `Playwright` desteği
- [ ] Araştırma raporlarını Markdown / PDF olarak dışa aktarma
- [ ] Genişletilmiş LLM Eval metrikleri (Faithfulness, Latency & Token maliyet takibi)
- [x] Tek bir monorepo / alt proje yapısına tam entegrasyon ve CI/CD (GitHub Actions)
