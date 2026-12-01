import asyncio
import json
import re
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)

GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FALLBACK_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-2.5-pro",
    "gemini-flash-latest",
)


class GeminiProvider(LLMProvider):
    """Async Google Gemini API provider using httpx and native JSON output."""

    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash") -> None:
        if not api_key or api_key == "your_gemini_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY eksik. .env dosyanıza geçerli bir Google AI Studio (AIza...) anahtarı ekleyin."
            )
        self.api_key = api_key
        self.model_name = model_name

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str | None = None,
    ) -> T:
        """Generate structured JSON validated against a Pydantic model."""
        schema_hint = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        full_prompt = (
            f"{prompt}\n\n"
            f"Return ONLY valid JSON matching this JSON Schema:\n{schema_hint}"
        )
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        raw_text = await self._call_with_fallback(payload)
        return response_model.model_validate_json(raw_text)

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate plain text output."""
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}
        return await self._call_with_fallback(payload)

    async def _call_with_fallback(self, payload: dict[str, Any]) -> str:
        """Try configured model first, falling back on 404 to compatible Gemini models."""
        models_to_try = [self.model_name] + [m for m in FALLBACK_MODELS if m != self.model_name]
        last_error = ""

        async with httpx.AsyncClient(timeout=45) as client:
            for model in models_to_try:
                url = GEMINI_ENDPOINT.format(model=model)
                try:
                    res = await self._post_with_retry(client, url, payload, max_retries=2)
                    if res.status_code in {404, 429, 503}:
                        last_error = f"Model '{model}' ({res.status_code}): {self._extract_error(res)}"
                        continue
                    if res.status_code >= 400:
                        detail = self._extract_error(res)
                        raise RuntimeError(f"Gemini API hatası ({res.status_code}): {detail}")

                    data = res.json()
                    candidates = data.get("candidates", [])
                    if not candidates:
                        raise RuntimeError(f"Boş Gemini yanıtı: {data}")
                    parts = candidates[0].get("content", {}).get("parts", [])
                    self.model_name = model
                    return "".join(part.get("text", "") for part in parts)
                except RuntimeError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    last_error = self._mask_key(str(exc))

        raise RuntimeError(
            f"Google Gemini sunucularında geçici yoğunluk var veya tüm yedek modeller yanıt veremedi: {last_error}"
        )

    async def _post_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        payload: dict[str, Any],
        max_retries: int = 3,
    ) -> httpx.Response:
        """Retry only on transient 429/5xx or network errors."""
        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                res = await client.post(url, params={"key": self.api_key}, json=payload)
                if res.status_code in {429, 500, 502, 503, 504} and attempt < max_retries - 1:
                    await asyncio.sleep(1.5 * (2**attempt))
                    continue
                return res
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt < max_retries - 1:
                    await asyncio.sleep(1.5 * (2**attempt))
        raise RuntimeError(f"Ağ hatası: {self._mask_key(str(last_exc))}")

    @staticmethod
    def _extract_error(res: httpx.Response) -> str:
        """Extract concise API error message without exposing the API key."""
        try:
            body = res.json()
            msg = body.get("error", {}).get("message") or res.text
        except Exception:  # noqa: BLE001
            msg = res.text
        return GeminiProvider._mask_key(msg)[:300]

    @staticmethod
    def _mask_key(text: str) -> str:
        """Mask any API key query parameter in error strings."""
        return re.sub(r"key=[^&\s'\"]+", "key=***", text)
