import json
from collections.abc import AsyncGenerator
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.agents.orchestrator import ResearchOrchestrator
from app.config import get_settings
from app.llm.base import LLMProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.schemas.research import ComparisonReport
from app.storage.history_db import HistoryRepository

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(
    title="DeepResearch AI",
    description="Akıllı Satın Alma & Karar Verme Ajanı",
    version="1.0.0",
)


def get_history_repo() -> HistoryRepository:
    """Create HistoryRepository using configured database path."""
    return HistoryRepository(db_path=get_settings().database_path)


def build_orchestrator() -> ResearchOrchestrator:
    """Instantiate ResearchOrchestrator with the configured LLM provider."""
    settings = get_settings()
    provider_name = settings.llm_provider.lower().strip()
    llm: LLMProvider
    if provider_name == "gemini":
        llm = GeminiProvider(api_key=settings.gemini_api_key, model_name=settings.model_name)
    else:
        llm = OpenAICompatibleProvider(
            api_key=settings.groq_api_key,
            model_name=settings.groq_model_name,
            base_url=settings.groq_base_url,
        )
    return ResearchOrchestrator(llm=llm, max_scrape_sources=settings.max_scrape_sources)


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """Render the main research dashboard."""
    repo = get_history_repo()
    history = await repo.list_recent(limit=10)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"history": history},
    )


@app.get("/api/history")
async def list_history() -> list[dict]:
    """List recent saved research reports."""
    repo = get_history_repo()
    return await repo.list_recent(limit=20)


@app.get("/api/history/{report_id}")
async def get_history_item(report_id: int) -> dict:
    """Fetch a single saved research report."""
    repo = get_history_repo()
    item = await repo.get_by_id(report_id)
    if not item:
        raise HTTPException(status_code=404, detail="Rapor bulunamadı.")
    return item


@app.get("/api/research/stream")
async def stream_research(
    query: str = Query(..., min_length=3, max_length=500),
) -> StreamingResponse:
    """Stream live multi-agent research progress and final report via SSE."""
    repo = get_history_repo()

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            orchestrator = build_orchestrator()
            async for event in orchestrator.run_stream(query):
                if event.get("stage") == "completed" and "data" in event:
                    report = ComparisonReport.model_validate(event["data"])
                    saved_id = await repo.save_report(report)
                    event["report_id"] = saved_id
                payload = json.dumps(event, ensure_ascii=False)
                yield f"data: {payload}\n\n"
        except Exception as exc:  # noqa: BLE001
            err_payload = json.dumps({"stage": "error", "message": str(exc)}, ensure_ascii=False)
            yield f"data: {err_payload}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
