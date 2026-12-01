import asyncio
import re
from urllib.parse import urlparse

import httpx
from lxml import html as lxml_html

from app.schemas.research import ScrapedSource, SearchResult

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

NOISE_PHRASES = (
    "enable javascript",
    "javascript is disabled",
    "verify you are human",
    "checking your browser",
    "attention required! | cloudflare",
    "please turn on javascript",
    "consent.yahoo.com",
    "manage your privacy",
    "accept all cookies",
)


class PageFetcher:
    """Fetches and extracts clean text from web pages concurrently."""

    def __init__(self, timeout: int = 15, max_chars: int = 8000) -> None:
        self.timeout = timeout
        self.max_chars = max_chars

    async def fetch_many(self, results: list[SearchResult]) -> list[ScrapedSource]:
        """Download and clean all search results concurrently."""
        async with httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            tasks = [self._fetch_one(client, res) for res in results]
            outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        sources: list[ScrapedSource] = []
        for item in outcomes:
            if isinstance(item, ScrapedSource) and len(item.content) >= 20:
                sources.append(item)
        return sources

    async def _fetch_one(self, client: httpx.AsyncClient, result: SearchResult) -> ScrapedSource | None:
        """Fetch a single URL and strip boilerplate HTML."""
        if not result.scrape_allowed:
            return self._fallback_from_snippet(result)
        try:
            response = await client.get(result.url)
            final_url = str(response.url)
            if "consent." in final_url or response.status_code >= 400:
                return self._fallback_from_snippet(result)
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                return self._fallback_from_snippet(result)

            cleaned = self.extract_clean_text(response.text)
            if len(cleaned) < 120 or self._is_noise_page(cleaned):
                return self._fallback_from_snippet(result)

            domain = urlparse(final_url).netloc.lower().removeprefix("www.")
            return ScrapedSource(
                url=final_url,
                title=result.title or domain,
                snippet=result.snippet,
                content=cleaned[: self.max_chars],
                domain=domain,
            )
        except Exception:  # noqa: BLE001
            return self._fallback_from_snippet(result)

    @staticmethod
    def _is_noise_page(text: str) -> bool:
        """Detect bot challenges or cookie-consent interstitial pages."""
        sample = text[:1200].lower()
        return any(phrase in sample for phrase in NOISE_PHRASES)

    @staticmethod
    def extract_clean_text(html_content: str) -> str:
        """Strip scripts, styles, navigation, and collapse whitespace using lxml."""
        if not html_content.strip():
            return ""
        doc = lxml_html.fromstring(html_content)
        for tag in doc.xpath("//script|//style|//noscript|//header|//footer|//nav|//aside"):
            parent = tag.getparent()
            if parent is not None:
                parent.remove(tag)
        raw_text = " ".join(doc.itertext())
        return re.sub(r"\s+", " ", raw_text).strip()

    @staticmethod
    def _fallback_from_snippet(result: SearchResult) -> ScrapedSource | None:
        """Use search title + snippet if page blocks scraping so useful metadata is not lost."""
        combined = f"{result.title}. {result.snippet}".strip(" .")
        if len(combined) < 20:
            return None
        domain = urlparse(result.url).netloc.lower().removeprefix("www.")
        return ScrapedSource(
            url=result.url,
            title=result.title or domain,
            snippet=result.snippet,
            content=combined,
            domain=domain,
        )
