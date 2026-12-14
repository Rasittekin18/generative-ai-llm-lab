# 🤖 Generative AI, LLM & NLP Laboratory

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-v0.2%2B-green?logo=langchain&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Transformers-yellow?logo=huggingface&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.x-red?logo=pytorch&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Agents-purple)
![FastAPI](https://img.shields.io/badge/FastAPI-RAG%20Apps-009688?logo=fastapi&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-AI%20Agents-EA4B71?logo=n8n&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-6C5CE7)
![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white)
[![CI](https://github.com/Rasittekin18/generative-ai-llm-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Rasittekin18/generative-ai-llm-lab/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/License-MIT-teal)

<br/>

**A state-of-the-art monorepo covering Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), LangChain, LangGraph, Hugging Face Transformers, Fine-Tuning (PEFT/LoRA), and Classic NLP.**  
Developed by **[Raşit Tekin](https://github.com/Rasittekin18)**.

[Modüller](#-modüller-ve-koleksiyonlar) • [Kurulum & Hazırlık](#-kurulum-ve-genel-kullanım) • [Teknolojiler](#-kullanılan-teknolojiler) • [İletişim](#-yazar)

</div>

---

## 📌 Genel Bakış (Overview)

Bu depo; klasik Doğal Dil İşleme (NLP) temellerinden başlayarak günümüzün en güncel **Üretken Yapay Zeka (Generative AI)**, **LLM Ajanları (Agents)**, **Gelişmiş RAG boru hatları** ve **Açık Kaynak Model Fine-Tuning** (Mistral 7B, PEFT/LoRA) uygulamalarını içeren kapsamlı bir laboratuvardır.

Tüm projeler kendi alt klasörlerinde modüler yapısını, kaynak kodlarını ve notebook'larını koruyarak organize edilmiştir.

---

## 📂 Modüller ve Koleksiyonlar

| # | Modül / Proje | Odak Alanı & İçerik | Temel Teknolojiler | Klasör Linki |
| :-: | :--- | :--- | :--- | :-: |
| 01 | **LangChain & RAG Applications** | Çeviri uygulamaları, bellekli sohbet botları, vektör veri tabanları (Vector Stores), ReAct ajanları ve LangGraph ile gelişmiş RAG mimarileri. | LangChain, LangGraph, Chroma/FAISS, OpenAI | [`/ai-applications-langchain-rag`](./ai-applications-langchain-rag) |
| 02 | **Building AI Apps with LangChain** | LLM zincirleri (Chains), Prompt Template mühendisliği ve harici araçları kullanan akıllı ajanlar. | LangChain, Python | [`/Building-AI-Applications-with-LangChain-LLMs`](./Building-AI-Applications-with-LangChain-LLMs) |
| 03 | **Hugging Face Transformers & GenAI** | Pipeline pratikleri, duygu analizi, çok dilli Varlık İsmi Tanıma (NER), Gradio arayüzleri, Mistral-7B metin üretimi, Fine-Tuning ve PEFT/LoRA. | Transformers, PyTorch, Gradio, Mistral-7B, PEFT | [`/generative-ai-nlp-huggingface`](./generative-ai-nlp-huggingface) |
| 04 | **Generative AI Master Handbook** | LLM iş akışları, RAG konseptleri, Chatbot geliştirme adımları ve Görme-Dil Modelleri (Vision-Language Models - VLM). | PyTorch, LLMs, Multimodal AI | [`/Generative_AI`](./Generative_AI) |
| 05 | **Comprehensive NLP Fundamentals** | Tokenization, Stemming, Lemmatization, POS Tagging, Word2Vec, GloVe, Nöral Makine Çevirisi (NMT) ve Görsel Başlıklandırma (Image Captioning). | NLTK, spaCy, Gensim, PyTorch | [`/Natural-Language-Processing-NLP-`](./Natural-Language-Processing-NLP-) |
| 06 | **IMDB Sentiment Analysis** | Film incelemeleri üzerinde metin ön işleme, vektörleştirme ve sınıflandırma modelleriyle duygu analizi. | Scikit-Learn, NLTK, Python | [`/IMDB-Sentiment-Analysis`](./IMDB-Sentiment-Analysis) |
| 07 | **LectureMind — Video & Ders Bilgi Stüdyosu** | YouTube/web bağlantıları ve yerel ders kayıtlarından zaman damgalı transkript, semantik konu bölümleme, sınav/ödev çıkarımı ve tıklanabilir zaman damgalı Hibrit RAG Soru-Cevap web uygulaması. | FastAPI, Faster-Whisper, Sentence-Transformers, BM25, yt-dlp | [`/LectureMind`](./LectureMind) |
| 08 | **ContextLingo — Bağlam Odaklı Masaüstü İngilizce Asistanı** | Windows'taki tüm uygulamalarda (`Alt+Q` / fare seçimi) çalışan, bağlam/deyim açıklamalı çift yönlü (EN↔TR) çeviri, ton seçmeli Yazma & Prompt Koçu (`Alt+W`), yerel Hugging Face NER, SQLite kelime defteri ve QLoRA fine-tuning şablonu. | FastAPI, PySide6, Win32 API, Transformers (NER), QLoRA/PEFT, SQLite | [`/ContextLingo`](./ContextLingo) |
| 09 | **n8n AI & Tech Telegram Bülteni Ajanı** | Sıfır ek API maliyeti ve sıfır topluluk paketi bağımlılığı ile her gün `12:30`'da Türkiye (Google News RSS) ve küresel (Hacker News AI `points>15`) yapay zekâ haberlerini yerel Ollama (`qwen2.5:3b`) veya OpenAI (`gpt-5-nano`) ile derleyip Telegram'a gönderen otonom n8n Agent iş akışı. | n8n, Ollama (`qwen2.5:3b`), HTTP Request Tool, RSS Read, Telegram Bot API | [`/n8n-AI-News-Telegram-Agent`](./n8n-AI-News-Telegram-Agent) |
| 10 | **ReceiptGuard AI — Fiş, Fatura & Garanti Takip Ajanı** | Fiş, fatura ve garanti belgelerini yerel VLM/PDF okuyucuyla JSON'a çeviren; belge düzenleme, UTF-8 BOM CSV dışa aktarım, kalıcı sohbet geçmişi, salt-okunur SQLite ve Türkçe SBERT RAG indeksi + Docker kurulumu sunan hibrit FastAPI uygulaması. | FastAPI, Ollama (`qwen3:4b`, `qwen2.5vl:3b`), Türkçe SBERT, SQLite, FAISS/NumPy, Docker | [`/ReceiptGuard-AI`](./ReceiptGuard-AI) |
| 11 | **WP-PC Pilot — WhatsApp Cep PC Kumandası & Antigravity MCP Ajanı *(🚧 Geliştirilmekte)*** | Ekstra uygulama veya ücretli API olmadan WhatsApp (*Kendime Mesaj*) üzerinden Windows PC'yi (ekran, dosya/klasör gezgini, pano, ses/medya, klavye, 2 adımlı onaylı komutlar) ve Antigravity/Gemini ajanlarını yöneten çift yönlü köprü + `stdio` TypeScript MCP sunucusu. | TypeScript, Node.js, MCP SDK, Baileys, Python, Google Antigravity SDK, Gemini API | [`/WP-PC-Pilot`](./WP-PC-Pilot) |
| 12 | **SecondBrain Assistant — Kişisel İkinci Beyin & Öğrenme Asistanı** | YouTube videoları, web makaleleri ve düz metinlerden 3 aşamalı çoklu ajan hattıyla (`Ingestor → Gemini Synthesizer → Archivist`) Türkçe yapılandırılmış özet, aktif hatırlama tekrar kartları, uzun düzenlenmiş tam transkript, Obsidian uyumlu `.md` notları, not içi sohbet, ücretsiz YouTube RSS kanal takibi ve Telegram botu sunan FastAPI + SSE web uygulaması. | FastAPI, SSE, Google GenAI SDK (`gemini-3-flash-preview`), Pydantic v2, SQLite, `youtube-transcript-api`, `trafilatura`, Telegram Bot API | [`/SecondBrain-Assistant`](./SecondBrain-Assistant) |
| 13 | **RepairCoach AI — Diferansiyel Ev & Cihaz Tamir Koçu *(🚧 Geliştirilmekte)*** | Tek seferde tahmin yürütmek yerine `LangGraph` `interrupt()` / `Command(resume=...)` döngüsüyle adım adım fiziksel eleme testleri yaptıran, güvenlik risklerini (`SafetyAssessment`) kilitleyen, yerel PDF kılavuzları (`ChromaDB`) + ücretsiz DuckDuckGo fallback kullanan multimodal (fotoğraf destekli) Gemini tamir koçu. | LangGraph, LangChain, Google Gemini (`flash-lite`/`flash`, Vision, `gemini-embedding-001`), ChromaDB, Pydantic v2, SQLite, DuckDuckGo, Streamlit | [`/RepairCoach-AI`](./RepairCoach-AI) |
| 14 | **DeepResearch AI — Akıllı Satın Alma & Karar Verme Ajanı *(🚧 Geliştirilmekte)*** | Doğal dildeki ürün/satın alma ihtiyaçlarını `Planner → Async Search/Scraping → TF-IDF RAG → Critic → Reporter` çok ajanlı boru hattıyla araştıran, çelişkileri denetleyen ve kaynak linkli karşılaştırma matrisi üreten FastAPI + SSE web uygulaması. | FastAPI, SSE, Groq / Gemini API, Pydantic v2, `ddgs`, `httpx`, `lxml`, `scikit-learn`, SQLite, `pytest` | [`/DeepResearch-AI`](./DeepResearch-AI) |
| 15 | **ArchLens Studio — Kod Tabanı Mimari Görselleştirici & Ajan Akış Simülatörü** | Harici API anahtarı gerektirmeden yerel proje klasörlerini (Python AST, JS/TS import, FastAPI endpoint, Docker/Compose, `AGENTS.md`/`.claude/` yapıları) deterministik olarak tarayıp tıklanabilir sistem mimarisi çıkaran; kaynak kod önizlemesi ve adım adım Agentic Engineering akış simülasyonları (*Context Stack, Ralph Loop, MCP vs Skills, Multi-Agent Swarm*) sunan masaüstü/web aracı. | FastAPI, Next.js 15, TypeScript, React Flow (`@xyflow/react`), Tailwind CSS, Python AST, SQLite, Docker | [`/ArchLens-Studio`](./ArchLens-Studio) |

---

## 🚀 Kurulum ve Genel Kullanım

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/Rasittekin18/generative-ai-llm-lab.git
cd generative-ai-llm-lab
```

### 2. Sanal Ortam Oluşturun
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Bağımlılıkları Yükleyin
```bash
pip install langchain langchain-community langgraph transformers torch datasets accelerate peft gradio faiss-cpu nltk spacy scikit-learn
```

### 4. Ortam Değişkenlerini (API Anahtarlarını) Ayarlayın
LangChain veya OpenAI tabanlı projeleri çalıştırmak için proje dizininde bir `.env` dosyası oluşturun:
```env
OPENAI_API_KEY="your-openai-api-key"
HUGGINGFACEHUB_API_TOKEN="your-hf-token"
```

### 5. Jupyter Notebook'ları Başlatın
```bash
jupyter notebook
```
İlgili klasöre girerek interaktif adımları inceleyebilir veya scriptleri doğrudan çalıştırabilirsiniz:
```bash
# Örnek: IMDB Duygu Analizini Çalıştırma
cd IMDB-Sentiment-Analysis
python IMDB_Sentiment_Analysis.py

# Örnek: LectureMind Web Stüdyosunu Başlatma
cd LectureMind
python launch.py

# Örnek: ContextLingo Masaüstü İngilizce Asistanını Başlatma
cd ContextLingo
python -B run_app.py

# Örnek: n8n AI & Tech Telegram Bülteni Ajanı için n8n ve Ollama'yı Başlatma
ollama serve
n8n   # Ardından http://localhost:5678 üzerinden workflows/*.json dosyasını içe aktarın

# Örnek: ReceiptGuard AI (Fiş, Fatura & Garanti Takip Ajanı) Web Uygulamasını Başlatma
cd ReceiptGuard-AI
uvicorn app:app --host 127.0.0.1 --port 8000 --reload

# Örnek: WP-PC Pilot (WhatsApp Cep PC Kumandası & MCP Sunucusu — Geliştirilmekte)
cd WP-PC-Pilot
npm install && npm run build && npm run start:bridge

# Örnek: SecondBrain Assistant (Kişisel İkinci Beyin & Öğrenme Asistanı) Başlatma
cd SecondBrain-Assistant
python run.py --open-browser

# Örnek: RepairCoach AI (Diferansiyel Ev & Cihaz Tamir Koçu — Geliştirilmekte) Başlatma
cd RepairCoach-AI
.\RepairCoachAI_Uygulamayi_Ac.vbs   # veya PowerShell: .\run_app.ps1

# Örnek: DeepResearch AI (Akıllı Satın Alma & Karar Verme Ajanı — Geliştirilmekte) Başlatma
cd DeepResearch-AI
.\DeepResearch_Baslat.bat           # veya: python launch_app.py

# Örnek: ArchLens Studio (Mimari Görselleştirici & Ajan Akış Simülatörü) Başlatma
cd ArchLens-Studio
.\ArchLens Studio.vbs               # veya Docker: .\scripts\start_windows.ps1
```

---

## 🛠️ Kullanılan Teknolojiler

- **LLM Orkestrasyonu & Ajanlar:** LangChain, LangGraph, Google GenAI SDK (Gemini), Groq API, Pydantic v2 Structured Outputs, MCP (Model Context Protocol), Google Antigravity SDK, n8n AI Agents, Ollama (`qwen3:4b`, `qwen2.5:3b`, `qwen2.5vl:3b`)
- **Model Kütüphaneleri & Transformers:** Hugging Face Transformers, Accelerate, PEFT (Parameter-Efficient Fine-Tuning)
- **Derin Öğrenme Çatısı:** PyTorch
- **Vektör Veri Tabanları & Geri Çağırma (Retrieval):** FAISS, ChromaDB, Türkçe SBERT, `scikit-learn` (TF-IDF)
- **Doğal Dil İşleme (NLP) & Ses:** NLTK, spaCy, Gensim, Faster-Whisper, BM25
- **Arayüz, Otomasyon & Dağıtım:** FastAPI, SSE, Next.js / React Flow (`@xyflow/react`), TypeScript / Node.js, SQLite, Docker, PySide6 (Windows Masaüstü), Gradio, Streamlit, Telegram Bot API, WhatsApp (Baileys)

---

## 👨‍💻 Yazar

**Raşit Tekin**  
*AI & Machine Learning Engineer | Electronics Background*  
- Web: [rasittekin.com](https://www.rasittekin.com/)  
- LinkedIn: [linkedin.com/in/rasittekin](https://linkedin.com/in/rasittekin)  
- GitHub: [@Rasittekin18](https://github.com/Rasittekin18)  
- E-posta: [info@rasittekin.com](mailto:info@rasittekin.com)  
- Konum: İstanbul, Türkiye

---

## 📄 Lisans

Bu projedeki tüm çalışmalar **MIT Lisansı** altında sunulmaktadır.
