"""Corrective RAG retriever: local manual lookup + relevance grading + free web fallback."""

from dataclasses import dataclass
import logging
from typing import Callable, Sequence

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from repair_coach.llm import invoke_structured_with_fallback
from repair_coach.rag.web_search import WebSearchHit, search_repair_web
from repair_coach.schemas import BatchDocumentRelevance, DeviceIntake, DocumentRelevance

logger = logging.getLogger(__name__)


@dataclass
class RetrievalBundle:
    """Combined local + web evidence retrieved for a repair case."""

    local_excerpts: list[str]
    web_excerpts: list[str]
    sources: list[str]
    used_web_fallback: bool


_BATCH_RELEVANCE_SYSTEM = (
    "Sen teknik servis dokümanı doğrulayıcısısın. Sana verilen numaralı kılavuz parçalarından "
    "hangilerinin kullanıcının cihazı, hata kodu veya belirtileriyle doğrudan alakalı olduğunu "
    "0 tabanlı indeksleriyle (`relevant_indices`) döndür."
)


def _format_device_query(intake: DeviceIntake) -> str:
    parts = [
        intake.brand if intake.brand != "Bilinmiyor" else "",
        intake.model if intake.model != "Bilinmiyor" else "",
        intake.device_type,
        intake.error_code,
        " ".join(intake.symptoms[:3]),
    ]
    return " ".join(p for p in parts if p).strip()


def grade_documents_batch(
    llm: BaseChatModel,
    device_summary: str,
    excerpts: list[str],
    fallback_llms: Sequence[BaseChatModel] = (),
) -> list[int]:
    """Grade all candidate chunks in a single structured LLM call."""
    if not excerpts:
        return []
    numbered = "\n\n".join(
        f"[{idx}] {text[:900]}" for idx, text in enumerate(excerpts)
    )
    messages = [
        SystemMessage(content=_BATCH_RELEVANCE_SYSTEM),
        HumanMessage(content=f"Cihaz: {device_summary}\n\nParçalar:\n{numbered}"),
    ]
    try:
        result = invoke_structured_with_fallback(
            llm,
            BatchDocumentRelevance,
            messages,
            fallback_llms=fallback_llms,
        )
        return [i for i in result.relevant_indices if 0 <= i < len(excerpts)]
    except Exception:
        # Backward compatibility for mock LLMs that only implement DocumentRelevance
        single_grader = llm.with_structured_output(DocumentRelevance)
        kept: list[int] = []
        for idx, excerpt in enumerate(excerpts):
            try:
                grade = single_grader.invoke(  # type: ignore[assignment]
                    [
                        SystemMessage(content=_BATCH_RELEVANCE_SYSTEM),
                        HumanMessage(content=f"Cihaz: {device_summary}\n\nParça:\n{excerpt[:1200]}"),
                    ]
                )
                if getattr(grade, "is_relevant", True):
                    kept.append(idx)
            except Exception:
                kept.append(idx)
        return kept


def retrieve_corrective_context(
    intake: DeviceIntake,
    llm: BaseChatModel,
    local_docs_fn: Callable[[str], list[Document]] | None = None,
    web_search_fn: Callable[[str, int], list[WebSearchHit]] = search_repair_web,
    max_web_results: int = 4,
    fallback_llms: Sequence[BaseChatModel] = (),
) -> RetrievalBundle:
    """Retrieve manual chunks locally, batch-grade them, and fall back to web search if needed."""
    query = _format_device_query(intake)
    device_summary = (
        f"{intake.brand} {intake.model} ({intake.device_type}), "
        f"Hata: {intake.error_code or 'Yok'}, Belirtiler: {', '.join(intake.symptoms)}"
    )

    local_excerpts: list[str] = []
    sources: list[str] = []

    if local_docs_fn is not None and query:
        try:
            candidates = local_docs_fn(query)
        except Exception as exc:  # pragma: no cover - storage resilience
            logger.warning("Yerel vektör araması hatası: %s", exc)
            candidates = []

        if candidates:
            kept_indices = grade_documents_batch(
                llm=llm,
                device_summary=device_summary,
                excerpts=[doc.page_content for doc in candidates],
                fallback_llms=fallback_llms,
            )
            for idx in kept_indices:
                doc = candidates[idx]
                src = doc.metadata.get("source", "Yerel Kılavuz")
                page = doc.metadata.get("page", "")
                label = f"{src} (s.{page})" if page else str(src)
                local_excerpts.append(f"[{label}]\n{doc.page_content}")
                if label not in sources:
                    sources.append(label)

    used_web_fallback = len(local_excerpts) == 0
    web_excerpts: list[str] = []

    if used_web_fallback and query:
        web_query = f"{query} arıza çözümü servis kılavuzu tamir"
        hits = web_search_fn(web_query, max_web_results)
        for hit in hits:
            excerpt = f"[{hit.title}]\n{hit.snippet}\nKaynak: {hit.url}".strip()
            web_excerpts.append(excerpt)
            if hit.url and hit.url not in sources:
                sources.append(hit.url)

    return RetrievalBundle(
        local_excerpts=local_excerpts,
        web_excerpts=web_excerpts,
        sources=sources,
        used_web_fallback=used_web_fallback,
    )
