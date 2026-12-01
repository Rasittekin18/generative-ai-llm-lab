from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.schemas.research import EvidenceChunk, ScrapedSource


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    """Split text into overlapping character chunks."""
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start += step
    return chunks


class EphemeralVectorStore:
    """In-memory TF-IDF vector store for fast, zero-dependency RAG evidence retrieval."""

    def __init__(self) -> None:
        self._records: list[dict[str, str]] = []

    def index_sources(self, sources: list[ScrapedSource]) -> int:
        """Chunk and index scraped sources. Returns total chunk count."""
        added = 0
        for source in sources:
            for chunk in chunk_text(source.content):
                self._records.append(
                    {
                        "text": chunk,
                        "url": source.url,
                        "title": source.title,
                    }
                )
                added += 1
        return added

    def retrieve(self, query: str, top_k: int = 10) -> list[EvidenceChunk]:
        """Retrieve the most relevant evidence chunks using TF-IDF cosine similarity."""
        if not self._records:
            return []

        corpus = [r["text"] for r in self._records]
        vectorizer = TfidfVectorizer(stop_words=None, ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(corpus + [query])
        doc_vectors = matrix[:-1]
        query_vector = matrix[-1]
        scores = cosine_similarity(query_vector, doc_vectors).flatten()

        ranked_indices = scores.argsort()[::-1][:top_k]
        return [
            EvidenceChunk(
                text=self._records[idx]["text"],
                url=self._records[idx]["url"],
                title=self._records[idx]["title"],
                score=round(float(scores[idx]), 4),
            )
            for idx in ranked_indices
        ]
