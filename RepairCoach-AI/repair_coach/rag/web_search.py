"""Zero-cost DuckDuckGo web search and clean HTML page loader."""

from dataclasses import dataclass
import logging
from bs4 import BeautifulSoup
import requests
from duckduckgo_search import DDGS

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WebSearchHit:
    """Normalized web search result item."""

    title: str
    url: str
    snippet: str


def search_repair_web(query: str, max_results: int = 4) -> list[WebSearchHit]:
    """Run a free DuckDuckGo search without requiring any API key."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    hits: list[WebSearchHit] = []
    try:
        with DDGS() as ddgs:
            raw_results = ddgs.text(cleaned_query, max_results=max_results)
            for item in raw_results or []:
                title = str(item.get("title", "")).strip()
                url = str(item.get("href", item.get("link", ""))).strip()
                snippet = str(item.get("body", item.get("snippet", ""))).strip()
                if title or snippet:
                    hits.append(WebSearchHit(title=title, url=url, snippet=snippet))
    except Exception as exc:  # pragma: no cover - network/rate-limit resilience
        logger.warning("DuckDuckGo araması başarısız oldu (%s): %s", cleaned_query, exc)
    return hits


def fetch_clean_page_excerpt(url: str, max_chars: int = 2500, timeout: int = 8) -> str:
    """Fetch a web page and extract clean readable text if possible."""
    if not url.startswith(("http://", "https://")):
        return ""
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "RepairCoachAI/1.0 (+diagnostic-research)"},
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        text = "\n".join(
            line.strip() for line in soup.get_text(separator="\n").splitlines() if line.strip()
        )
        return text[:max_chars]
    except Exception as exc:  # pragma: no cover - network resilience
        logger.debug("Sayfa çekilemedi (%s): %s", url, exc)
        return ""
