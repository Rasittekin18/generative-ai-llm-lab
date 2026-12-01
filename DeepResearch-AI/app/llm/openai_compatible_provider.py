import asyncio
import json
import re
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class OpenAICompatibleProvider(LLMProvider):
    """Async provider for OpenAI-compatible chat/completions APIs (Groq, OpenRouter, DeepSeek, Ollama)."""

    def __init__(
        self,
        api_key: str,
        model_name: str = "llama-3.3-70b-versatile",
        base_url: str = "https://api.groq.com/openai/v1",
        fallback_models: tuple[str, ...] = (
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-120b",
            "qwen/qwen3-32b",
            "llama-3.1-8b-instant",
        ),
    ) -> None:
        if not api_key:
            raise ValueError("LLM API key is missing. Set it in your .env file.")
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.fallback_models = fallback_models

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
            f"IMPORTANT: Respond ONLY with a valid JSON object matching this schema "
            f"(no markdown fences, no commentary):\n{schema_hint}"
        )
        messages: list[dict[str, str]] = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": full_prompt})

        try:
            raw_text = await self._call_with_fallback(messages, json_mode=True)
            cleaned_json = self._extract_json(raw_text)
            return response_model.model_validate_json(cleaned_json)
        except Exception:
            # Fallback without strict response_format if provider returns 400 failed_generation
            raw_text = await self._call_with_fallback(messages, json_mode=False)
            cleaned_json = self._extract_json(raw_text)
            return response_model.model_validate_json(cleaned_json)

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate plain text output."""
        messages: list[dict[str, str]] = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})
        return await self._call_with_fallback(messages, json_mode=False)

    async def _call_with_fallback(
        self,
        messages: list[dict[str, str]],
        json_mode: bool,
    ) -> str:
        """Try primary model first, then dynamically discovered active models on 404/429/503."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        last_error = ""
        tried: set[str] = set()

        async with httpx.AsyncClient(timeout=45) as client:
            models_to_try = [self.model_name] + [m for m in self.fallback_models if m != self.model_name]
            idx = 0
            discovered = False

            while idx < len(models_to_try):
                model = models_to_try[idx]
                idx += 1
                if model in tried:
                    continue
                tried.add(model)

                payload: dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "temperature": 0.2 if json_mode else 0.3,
                }
                if json_mode:
                    payload["response_format"] = {"type": "json_object"}

                res = await self._post_with_retry(client, url, headers, payload, max_retries=2)
                if res.status_code in {404, 429, 503}:
                    last_error = f"Model '{model}' ({res.status_code}): {self._extract_error(res)}"
                    if not discovered:
                        discovered = True
                        extra_models = await self._discover_models(client, headers)
                        models_to_try.extend(m for m in extra_models if m not in tried)
                    continue
                if res.status_code == 400 and json_mode:
                    # Retry same model without json_mode if strict json_object validation rejects output
                    payload.pop("response_format", None)
                    res = await self._post_with_retry(client, url, headers, payload, max_retries=1)
                if res.status_code >= 400:
                    raise RuntimeError(f"LLM API hatası ({res.status_code}): {self._extract_error(res)}")

                data = res.json()
                choices = data.get("choices", [])
                if not choices:
                    raise RuntimeError(f"Boş LLM yanıtı: {data}")
                self.model_name = model
                return choices[0].get("message", {}).get("content", "")

        raise RuntimeError(f"LLM API çağrısı başarısız oldu: {last_error}")

    @staticmethod
    def _is_chat_model(model_id: str) -> bool:
        """Filter out audio, TTS, embedding, and guard models."""
        lowered = model_id.lower()
        excluded = ("whisper", "tts", "guard", "orpheus", "embed", "rerank", "vision-preview")
        return not any(tok in lowered for tok in excluded)

    async def _discover_models(self, client: httpx.AsyncClient, headers: dict[str, str]) -> list[str]:
        """Fetch currently available chat models from the provider's /models endpoint."""
        try:
            res = await client.get(f"{self.base_url}/models", headers=headers)
            if res.status_code >= 400:
                return []
            items = res.json().get("data", [])
            ids = [m.get("id", "") for m in items if isinstance(m, dict) and m.get("id")]
            return [mid for mid in ids if self._is_chat_model(mid)]
        except Exception:  # noqa: BLE001
            return []

    async def _post_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        max_retries: int = 2,
    ) -> httpx.Response:
        """Retry transient 429/5xx or network errors."""
        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                res = await client.post(url, headers=headers, json=payload)
                if res.status_code in {429, 500, 502, 503, 504} and attempt < max_retries - 1:
                    await asyncio.sleep(1.0 * (2**attempt))
                    continue
                return res
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt < max_retries - 1:
                    await asyncio.sleep(1.0 * (2**attempt))
        raise RuntimeError(f"Ağ hatası: {last_exc}")

    @staticmethod
    def _extract_json(text: str) -> str:
        """Strip optional <think> blocks, markdown fences, and surrounding text around JSON."""
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
        fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
        if fence_match:
            return fence_match.group(1).strip()
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            return cleaned[start : end + 1]
        return cleaned

    @staticmethod
    def _extract_error(res: httpx.Response) -> str:
        try:
            body = res.json()
            msg = body.get("error", {}).get("message") or res.text
        except Exception:  # noqa: BLE001
            msg = res.text
        return str(msg)[:300]
