"""Document loading, chunking, and persistent ChromaDB indexing for device manuals."""

from pathlib import Path
from typing import Iterable

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from repair_coach.config import Settings, get_settings

COLLECTION_NAME = "device_manuals"


def load_pdf_documents(pdf_path: Path, device_hint: str = "") -> list[Document]:
    """Extract text page-by-page from a PDF manual into LangChain Document objects."""
    reader = PdfReader(str(pdf_path))
    docs: list[Document] = []
    for page_idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": pdf_path.name,
                    "page": page_idx,
                    "device_hint": device_hint or pdf_path.stem,
                },
            )
        )
    return docs


def load_text_documents(text_path: Path, device_hint: str = "") -> list[Document]:
    """Load a plain-text or Markdown manual file into a Document."""
    content = text_path.read_text(encoding="utf-8", errors="replace").strip()
    if not content:
        return []
    return [
        Document(
            page_content=content,
            metadata={
                "source": text_path.name,
                "page": 1,
                "device_hint": device_hint or text_path.stem,
            },
        )
    ]


def load_manual_file(file_path: Path, device_hint: str = "") -> list[Document]:
    """Load a supported manual file (.pdf, .txt, .md)."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf_documents(file_path, device_hint=device_hint)
    if suffix in {".txt", ".md"}:
        return load_text_documents(file_path, device_hint=device_hint)
    raise ValueError(f"Desteklenmeyen dosya türü: {file_path.suffix}. (.pdf, .txt, .md kullanın)")


def split_manual_documents(
    documents: Iterable[Document],
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[Document]:
    """Split manual documents into overlapping semantic chunks."""
    doc_list = list(documents)
    if not doc_list:
        return []
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(doc_list)


def get_vectorstore(
    embeddings: Embeddings,
    settings: Settings | None = None,
    collection_name: str = COLLECTION_NAME,
) -> Chroma:
    """Open or initialize the persistent Chroma vector store."""
    cfg = settings or get_settings()
    cfg.ensure_directories()
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(cfg.chroma_dir),
    )


def ingest_manual_files(
    file_paths: Iterable[Path],
    embeddings: Embeddings,
    settings: Settings | None = None,
    device_hint: str = "",
    collection_name: str = COLLECTION_NAME,
) -> int:
    """Parse, chunk, and store manual files into ChromaDB. Returns chunk count."""
    raw_docs: list[Document] = []
    for path in file_paths:
        raw_docs.extend(load_manual_file(path, device_hint=device_hint))

    chunks = split_manual_documents(raw_docs)
    if not chunks:
        return 0

    vectorstore = get_vectorstore(
        embeddings=embeddings,
        settings=settings,
        collection_name=collection_name,
    )
    vectorstore.add_documents(chunks)
    return len(chunks)


def ingest_sample_manuals_if_empty(
    embeddings: Embeddings,
    settings: Settings | None = None,
) -> int:
    """Seed the vector store with bundled sample manuals if it is currently empty."""
    cfg = settings or get_settings()
    vectorstore = get_vectorstore(embeddings=embeddings, settings=cfg)
    existing = vectorstore.get(limit=1)
    if existing and existing.get("ids"):
        return 0

    sample_files = sorted(
        p
        for p in cfg.sample_manuals_dir.glob("*")
        if p.suffix.lower() in {".pdf", ".txt", ".md"}
    )
    if not sample_files:
        return 0
    return ingest_manual_files(sample_files, embeddings=embeddings, settings=cfg)
