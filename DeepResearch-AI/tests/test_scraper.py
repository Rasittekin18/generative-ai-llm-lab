from app.rag.vector_store import chunk_text
from app.scraping.fetcher import PageFetcher
from app.scraping.search import WebSearcher


def test_extract_clean_text_removes_boilerplate() -> None:
    html = """
    <html>
      <head><script>console.log('x')</script><style>.a{}</style></head>
      <body>
        <nav>Menu</nav>
        <main><h1>Laptop İnceleme</h1><p>Çok sessiz ve 16GB RAM.</p></main>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """
    cleaned = PageFetcher.extract_clean_text(html)
    assert "Laptop İnceleme" in cleaned
    assert "Çok sessiz ve 16GB RAM." in cleaned
    assert "console.log" not in cleaned
    assert "Menu" not in cleaned
    assert "Copyright" not in cleaned


def test_blocked_domains() -> None:
    assert WebSearcher._is_blocked("https://www.youtube.com/watch?v=123") is True
    assert WebSearcher._is_blocked("https://www.techradar.com/reviews/laptop") is False


def test_chunk_text_overlap() -> None:
    text = "A" * 1500
    chunks = chunk_text(text, chunk_size=600, overlap=100)
    assert len(chunks) == 3
    assert len(chunks[0]) == 600
