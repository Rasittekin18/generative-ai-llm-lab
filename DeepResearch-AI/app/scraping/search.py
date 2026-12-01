import asyncio
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

import httpx
from lxml import html as lxml_html

from app.schemas.research import SearchResult

try:
    from ddgs import DDGS
except ImportError:  # pragma: no cover
    try:
        from duckduckgo_search import DDGS  # type: ignore[no-redef]
    except ImportError:
        DDGS = None  # type: ignore[assignment,misc]

BLOCKED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "pinterest.com",
    "news.google.com",
    "consent.yahoo.com",
    "consent.google.com",
}

SEARCH_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


class WebSearcher:
    """Async multi-engine web searcher using ddgs with HTTP fallbacks."""

    def __init__(self, max_results_per_query: int = 5, timeout: int = 15) -> None:
        self.max_results_per_query = max_results_per_query
        self.timeout = timeout

    async def search_many(self, queries: list[str], max_total: int = 8) -> list[SearchResult]:
        """Run multiple queries concurrently and return deduplicated search results."""
        async with httpx.AsyncClient(
            headers=SEARCH_HEADERS,
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            tasks = [self._search_single(client, q) for q in queries]
            batches = await asyncio.gather(*tasks, return_exceptions=True)

        seen_urls: set[str] = set()
        results: list[SearchResult] = []
        for batch in batches:
            if isinstance(batch, Exception):
                continue
            for item in batch:
                if item.url in seen_urls or self._is_blocked(item.url):
                    continue
                seen_urls.add(item.url)
                results.append(item)
                if len(results) >= max_total:
                    return results
        return results

    async def _search_single(self, client: httpx.AsyncClient, query: str) -> list[SearchResult]:
        """Use ddgs first (best anti-bot reliability), then HTTP fallbacks."""
        if DDGS is not None:
            try:
                hits = await self._search_ddgs(query)
                if hits:
                    return hits
            except Exception:  # noqa: BLE001
                pass

        for engine in (self._search_ddg_html, self._search_brave, self._search_mojeek, self._search_reddit):
            try:
                hits = await engine(client, query)
                if hits:
                    return hits
            except Exception:  # noqa: BLE001
                continue
        return []

    async def _search_ddgs(self, query: str) -> list[SearchResult]:
        """Run ddgs text search in a worker thread."""
        def _run() -> list[dict]:
            with DDGS() as ddgs:
                return list(ddgs.text(query, max_results=self.max_results_per_query))

        raw_hits = await asyncio.to_thread(_run)
        hits: list[SearchResult] = []
        for hit in raw_hits:
            url = hit.get("href") or hit.get("url") or ""
            title = (hit.get("title") or "").strip()
            snippet = (hit.get("body") or hit.get("snippet") or "").strip()
            if url.startswith("http") and not self._is_blocked(url):
                hits.append(SearchResult(url=url, title=title, snippet=snippet))
        return hits

    async def _search_ddg_html(self, client: httpx.AsyncClient, query: str) -> list[SearchResult]:
        """Query DuckDuckGo HTML endpoint."""
        res = await client.get(f"https://html.duckduckgo.com/html/?q={quote_plus(query)}")
        if res.status_code >= 400 or "anomaly-modal" in res.text or "challenge-form" in res.text:
            return []
        doc = lxml_html.fromstring(res.text)
        hits: list[SearchResult] = []
        for node in doc.xpath("//div[contains(@class, 'result')]")[: self.max_results_per_query]:
            a_nodes = node.xpath(".//a[contains(@class, 'result__a')]")
            if not a_nodes:
                continue
            url = self._decode_ddg_url(a_nodes[0].get("href", ""))
            title = "".join(a_nodes[0].itertext()).strip()
            snip_nodes = node.xpath(".//*[contains(@class, 'result__snippet')]")
            snippet = "".join(snip_nodes[0].itertext()).strip() if snip_nodes else title
            if url.startswith("http") and not self._is_blocked(url):
                hits.append(SearchResult(url=url, title=title, snippet=snippet))
        return hits

    async def _search_brave(self, client: httpx.AsyncClient, query: str) -> list[SearchResult]:
        """Query Brave Search HTML endpoint."""
        res = await client.get(f"https://search.brave.com/search?q={quote_plus(query)}")
        if res.status_code >= 400 or "PoW Captcha" in res.text:
            return []
        doc = lxml_html.fromstring(res.text)
        hits: list[SearchResult] = []
        for block in doc.xpath("//div[@data-type='web']")[: self.max_results_per_query]:
            a_nodes = block.xpath(".//a[starts-with(@href, 'http')]")
            if not a_nodes:
                continue
            url = a_nodes[0].get("href", "")
            title = "".join(a_nodes[0].itertext()).strip()
            desc_nodes = block.xpath(".//*[contains(@class, 'snippet-description')]")
            snippet = "".join(desc_nodes[0].itertext()).strip() if desc_nodes else title
            if url.startswith("http") and not self._is_blocked(url):
                hits.append(SearchResult(url=url, title=title, snippet=snippet))
        return hits

    async def _search_mojeek(self, client: httpx.AsyncClient, query: str) -> list[SearchResult]:
        """Query Mojeek HTML search."""
        res = await client.get(f"https://www.mojeek.com/search?q={quote_plus(query)}")
        if res.status_code >= 400:
            return []
        doc = lxml_html.fromstring(res.text)
        hits: list[SearchResult] = []
        for li in doc.xpath("//ul[contains(@class, 'results-standard')]/li")[: self.max_results_per_query]:
            a_nodes = li.xpath(".//a[contains(@class, 'title')]")
            if not a_nodes:
                continue
            url = a_nodes[0].get("href", "")
            title = "".join(a_nodes[0].itertext()).strip()
            s_nodes = li.xpath(".//p[contains(@class, 's')]")
            snippet = "".join(s_nodes[0].itertext()).strip() if s_nodes else title
            if url.startswith("http") and not self._is_blocked(url):
                hits.append(SearchResult(url=url, title=title, snippet=snippet))
        return hits

    async def _search_reddit(self, client: httpx.AsyncClient, query: str) -> list[SearchResult]:
        """Query Reddit public search JSON API for real user reviews and discussions."""
        res = await client.get(
            f"https://www.reddit.com/search.json?q={quote_plus(query)}&limit={self.max_results_per_query}",
            headers={"User-Agent": "DeepResearchAI/1.0"},
        )
        if res.status_code >= 400:
            return []
        children = res.json().get("data", {}).get("children", [])
        hits: list[SearchResult] = []
        for child in children:
            post = child.get("data", {})
            permalink = post.get("permalink", "")
            title = (post.get("title") or "").strip()
            selftext = (post.get("selftext") or "").strip()[:500]
            if permalink and title:
                hits.append(
                    SearchResult(
                        url=f"https://www.reddit.com{permalink}",
                        title=title,
                        snippet=selftext or title,
                    )
                )
        return hits

    @staticmethod
    def _decode_ddg_url(href: str) -> str:
        if "duckduckgo.com/l/?" in href or href.startswith("//duckduckgo.com/l/?"):
            uddg = parse_qs(urlparse(href).query).get("uddg")
            if uddg:
                return unquote(uddg[0])
        return href

    @staticmethod
    def _is_blocked(url: str) -> bool:
        domain = urlparse(url).netloc.lower().removeprefix("www.")
        return any(domain == blocked or domain.endswith(f".{blocked}") for blocked in BLOCKED_DOMAINS)
