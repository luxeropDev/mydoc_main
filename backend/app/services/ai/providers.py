"""LLM provider adapters for the MyDoc AI Protocol Assistant.

Each provider receives a system prompt, a user prompt and a JSON schema and must return the raw
JSON text produced by the model. Validation/grounding happens in AIProtocolService, never here.
Providers never log prompts or responses (they may contain clinical notes).
"""
from __future__ import annotations

from typing import Any, Optional, Protocol

import httpx

from app.core.config import Settings


class LLMProviderError(Exception):
    """Provider failed (network, HTTP error, malformed envelope). Message is safe to show."""


class LLMTimeoutError(LLMProviderError):
    pass


class LLMProvider(Protocol):
    name: str
    model: str

    async def generate_json(self, *, system_prompt: str, user_prompt: str, schema: dict[str, Any]) -> str:
        ...


def _safe_http_error(provider: str, resp: httpx.Response) -> LLMProviderError:
    # Never include response body / headers (could echo the key or the prompt).
    return LLMProviderError(f"{provider}: внешний AI-сервис вернул ошибку HTTP {resp.status_code}.")


class _HttpProvider:
    name = "base"
    default_base_url = ""
    default_model = ""

    def __init__(self, settings: Settings, transport: Optional[httpx.AsyncBaseTransport] = None) -> None:
        self._settings = settings
        self._transport = transport
        self.model = settings.ai_model.strip() or self.default_model
        self.base_url = (settings.ai_base_url.strip() or self.default_base_url).rstrip("/")

    async def _post(self, url: str, *, json_body: dict[str, Any], headers: dict[str, str], params: Optional[dict[str, str]] = None) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self._settings.ai_timeout_seconds, transport=self._transport) as client:
                resp = await client.post(url, json=json_body, headers=headers, params=params)
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(f"{self.name}: превышено время ожидания ответа AI-сервиса.") from exc
        except httpx.TransportError as exc:
            raise LLMProviderError(f"{self.name}: AI-сервис недоступен.") from exc
        if resp.status_code >= 400:
            raise _safe_http_error(self.name, resp)
        if len(resp.content) > self._settings.ai_max_output_bytes * 4:
            raise LLMProviderError(f"{self.name}: ответ AI-сервиса превышает допустимый размер.")
        try:
            data = resp.json()
        except ValueError as exc:
            raise LLMProviderError(f"{self.name}: AI-сервис вернул некорректный ответ.") from exc
        if not isinstance(data, dict):
            raise LLMProviderError(f"{self.name}: AI-сервис вернул некорректный ответ.")
        return data


class OllamaProvider(_HttpProvider):
    """Local Ollama server: clinical text never leaves the machine running the BFF."""

    name = "ollama"
    default_base_url = "http://127.0.0.1:11434"
    default_model = "qwen3.5:4b"

    async def generate_json(self, *, system_prompt: str, user_prompt: str, schema: dict[str, Any]) -> str:
        data = await self._post(
            f"{self.base_url}/api/chat",
            json_body={
                "model": self.model,
                "stream": False,
                "think": False,
                "format": schema,
                "keep_alive": "30m",
                # Short prompts: a 2k context keeps the local model's memory footprint small.
                "options": {"temperature": 0, "num_ctx": 2048},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            headers={"Content-Type": "application/json"},
        )
        msg = data.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, str):
            raise LLMProviderError("ollama: AI-сервис вернул пустой ответ.")
        return content


class OpenAICompatibleProvider(_HttpProvider):
    """OpenAI Chat Completions (or any compatible endpoint) with JSON-schema structured output."""

    name = "openai"
    default_base_url = "https://api.openai.com/v1"
    default_model = "gpt-4o-mini"

    async def generate_json(self, *, system_prompt: str, user_prompt: str, schema: dict[str, Any]) -> str:
        data = await self._post(
            f"{self.base_url}/chat/completions",
            json_body={
                "model": self.model,
                "temperature": 0,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "protocol_draft", "schema": schema, "strict": True},
                },
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self._settings.ai_api_key.strip()}"},
        )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError("openai: AI-сервис вернул пустой ответ.") from exc
        if not isinstance(content, str):
            raise LLMProviderError("openai: AI-сервис вернул пустой ответ.")
        return content


class GeminiProvider(_HttpProvider):
    name = "gemini"
    default_base_url = "https://generativelanguage.googleapis.com/v1beta"
    default_model = "gemini-2.0-flash"

    async def generate_json(self, *, system_prompt: str, user_prompt: str, schema: dict[str, Any]) -> str:
        data = await self._post(
            f"{self.base_url}/models/{self.model}:generateContent",
            json_body={
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": 0,
                    "responseMimeType": "application/json",
                    "responseSchema": schema,
                },
            },
            # Key in header, not URL query, so it never lands in access logs.
            headers={"Content-Type": "application/json", "x-goog-api-key": self._settings.ai_api_key.strip()},
        )
        try:
            content = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError("gemini: AI-сервис вернул пустой ответ.") from exc
        if not isinstance(content, str):
            raise LLMProviderError("gemini: AI-сервис вернул пустой ответ.")
        return content


PROVIDERS: dict[str, type[_HttpProvider]] = {
    "ollama": OllamaProvider,
    "openai": OpenAICompatibleProvider,
    "gemini": GeminiProvider,
}

# Providers that require an API key (Ollama runs locally without one).
KEY_REQUIRED = {"openai", "gemini"}


def build_provider(settings: Settings, transport: Optional[httpx.AsyncBaseTransport] = None) -> Optional[LLMProvider]:
    cls = PROVIDERS.get(settings.ai_provider.strip().lower())
    if cls is None:
        return None
    return cls(settings, transport=transport)

