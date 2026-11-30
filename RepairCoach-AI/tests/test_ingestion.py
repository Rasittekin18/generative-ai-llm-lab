"""Unit tests for manual ingestion, chunking, and ChromaDB retrieval using fake embeddings."""

import hashlib
from pathlib import Path

from langchain_core.embeddings import Embeddings

from repair_coach.config import Settings
from repair_coach.rag.ingestion import (
    get_vectorstore,
    ingest_manual_files,
    load_manual_file,
    split_manual_documents,
)


class DeterministicHashEmbeddings(Embeddings):
    """Offline 32-dim hash embedding for fast, quota-free Chroma tests."""

    def _embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.lower().encode("utf-8")).digest()
        return [b / 255.0 for b in digest]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


def test_split_and_ingest_text_manual(tmp_path: Path):
    manual = tmp_path / "kombi.txt"
    manual.write_text(
        ("F28 hatası gaz akışı kesildiğinde veya iyonizasyon elektrodu kirliyken oluşur. " * 25),
        encoding="utf-8",
    )

    docs = load_manual_file(manual, device_hint="Vaillant Kombi")
    assert len(docs) == 1
    small_chunks = split_manual_documents(docs, chunk_size=300, chunk_overlap=40)
    assert len(small_chunks) >= 2
    default_chunks = split_manual_documents(docs)

    cfg = Settings(
        google_api_key="dummy-key-for-test",
        data_dir=tmp_path,
        chroma_dir=tmp_path / "chroma",
        checkpoint_db_path=tmp_path / "cp.db",
        sample_manuals_dir=tmp_path / "samples",
    )
    cfg.ensure_directories()

    embeddings = DeterministicHashEmbeddings()
    count = ingest_manual_files(
        [manual],
        embeddings=embeddings,
        settings=cfg,
        device_hint="Vaillant Kombi",
        collection_name="test_manuals",
    )
    assert count == len(default_chunks)

    vs = get_vectorstore(embeddings=embeddings, settings=cfg, collection_name="test_manuals")
    results = vs.similarity_search("F28 gaz", k=2)
    assert len(results) == 2
    assert "F28" in results[0].page_content
