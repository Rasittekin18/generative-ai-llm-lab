"""Gemini LLM and embedding factory with clean validation and multimodal support."""

import base64
import logging
from pathlib import Path
from typing import Any, Sequence, TypeVar

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from pydantic import BaseModel

from repair_coach.config import Settings, get_settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class MissingAPIKeyError(RuntimeError):
    """Raised when GOOGLE_API_KEY is missing or left as the placeholder value."""


def validate_google_api_key(settings: Settings | None = None) -> str:
    """Validate and return the Google API key from settings."""
    cfg = settings or get_settings()
    key = (cfg.google_api_key or "").strip()
    if not key or key == "your_gemini_api_key_here":
        raise MissingAPIKeyError(
            "GOOGLE_API_KEY ayarlı değil. Lütfen .env dosyasına veya arayüzdeki API anahtarı "
            "alanına geçerli bir Google AI Studio (Gemini) API anahtarı girin."
        )
    return key


def create_gemini_llm(
    settings: Settings | None = None,
    temperature: float = 0.0,
    model_override: str | None = None,
    max_retries: int = 1,
) -> BaseChatModel:
    """Create a configured ChatGoogleGenerativeAI instance."""
    cfg = settings or get_settings()
    api_key = validate_google_api_key(cfg)
    chosen_model = model_override or cfg.gemini_model
    kwargs: dict[str, Any] = {
        "model": chosen_model,
        "google_api_key": api_key,
        "max_retries": max_retries,
    }
    # flash-lite models ignore custom temperature and emit a noisy warning if set
    if "flash-lite" not in chosen_model:
        kwargs["temperature"] = temperature
    return ChatGoogleGenerativeAI(**kwargs)


def create_gemini_embeddings(settings: Settings | None = None) -> Embeddings:
    """Create a configured GoogleGenerativeAIEmbeddings instance."""
    cfg = settings or get_settings()
    api_key = validate_google_api_key(cfg)
    return GoogleGenerativeAIEmbeddings(
        model=cfg.gemini_embedding_model,
        google_api_key=api_key,
        output_dimensionality=cfg.gemini_embedding_dim,
    )


def encode_image_as_data_url(
    image_bytes: bytes | None = None,
    image_path: str | Path | None = None,
    mime_type: str = "image/jpeg",
) -> str:
    """Encode raw image bytes or a file path into a base64 data URL for Gemini Vision."""
    if image_bytes is None:
        if image_path is None:
            raise ValueError("image_bytes veya image_path sağlanmalıdır.")
        path = Path(image_path)
        image_bytes = path.read_bytes()
        suffix = path.suffix.lower()
        if suffix == ".png":
            mime_type = "image/png"
        elif suffix == ".webp":
            mime_type = "image/webp"

    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def build_multimodal_content(
    text: str, image_data_url: str | None = None
) -> list[dict[str, Any]]:
    """Build a LangChain multimodal HumanMessage content payload."""
    blocks: list[dict[str, Any]] = [{"type": "text", "text": text}]
    if image_data_url:
        blocks.append({"type": "image_url", "image_url": {"url": image_data_url}})
    return blocks


def create_fallback_llms(
    settings: Settings | None = None,
    primary_model: str | None = None,
    temperature: float = 0.0,
) -> list[BaseChatModel]:
    """Create ordered fallback LLMs to survive transient 503/429 quota spikes."""
    cfg = settings or get_settings()
    chosen_primary = primary_model or cfg.gemini_model
    llms: list[BaseChatModel] = []
    for candidate in cfg.gemini_fallback_models:
        if candidate != chosen_primary:
            llms.append(
                create_gemini_llm(
                    settings=cfg,
                    temperature=temperature,
                    model_override=candidate,
                )
            )
    return llms


def invoke_structured_with_fallback(
    primary_llm: BaseChatModel,
    schema: type[T],
    messages: Any,
    fallback_llms: Sequence[BaseChatModel] = (),
) -> T:
    """Invoke .with_structured_output(schema) with automatic fallback across models."""
    candidates = [primary_llm, *fallback_llms]
    last_exc: Exception | None = None
    for idx, llm in enumerate(candidates):
        try:
            structured = llm.with_structured_output(schema)
            return structured.invoke(messages)  # type: ignore[return-value]
        except Exception as exc:
            last_exc = exc
            if idx < len(candidates) - 1:
                logger.warning(
                    "Model çağrısı başarısız (%s), yedek modele geçiliyor: %s",
                    type(exc).__name__,
                    exc,
                )
    assert last_exc is not None
    raise last_exc
