"""MyDoc AI — Protocol Assistant.

Turns a doctor's free-text notes into a *draft* of structured protocol fields.
Safety model (defence in depth):
  1. Prompt forbids diagnoses, invented findings, prescriptions and dosages.
  2. Input guard: notes containing an IIN or phone number are rejected (no identifiers sent to an LLM).
  3. Output is parsed as JSON and validated against a strict Pydantic schema.
  4. Grounding check: every non-empty field must be supported by the doctor's own text
     (content-word overlap + every number must occur in the source). Unsupported fields are blanked
     and reported in ``removed_fields`` / ``clarification_needed``.
  5. Result is always ``status=draft``; nothing is saved, signed or sent to MyDoc by this service.
Notes and model output are never logged.
"""
from __future__ import annotations

import asyncio
import json
import re
import threading
import time
from typing import Optional

import httpx
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.schemas.ai import AI_DRAFT_FIELDS, AIProtocolDraft, AIStatusResponse, AIStructureResponse
from app.services.ai.providers import (
    KEY_REQUIRED,
    LLMProvider,
    LLMProviderError,
    LLMTimeoutError,
    build_provider,
)

logger = get_logger(__name__)

PROTOCOL_TYPE_LABELS = {
    "specialist": "Протокол осмотра специалиста",
    "ultrasound": "Протокол УЗИ-диагностики",
    "consultation": "Консультативный приём",
    "certificate": "Справка / заключение",
}

FIELD_LABELS = {
    "complaints": "Жалобы",
    "anamnesis": "Анамнез",
    "objective_exam": "Объективный осмотр",
    "examination_results": "Результаты обследований",
    "doctor_conclusion": "Заключение врача",
    "recommendations": "Рекомендации",
}

SYSTEM_PROMPT = (
    "Ты — инструмент структурирования текста врача в медицинской информационной системе. "
    "Твоя единственная задача — разнести по полям протокола ТОЛЬКО ту информацию, которая явно "
    "написана врачом в заметках. Ты не медицинский специалист.\n"
    "Строго запрещено: ставить или предлагать диагноз; добавлять симптомы, жалобы, показатели, "
    "результаты обследований, которых нет в тексте; придумывать назначения, препараты, дозировки, "
    "рекомендации. Не перефразируй смысл, сохраняй формулировки врача.\n"
    "Если для поля нет информации в тексте — верни пустую строку \"\". "
    "Фразы-намерения вроде «необходимо внести результаты осмотра» НЕ являются содержимым полей. "
    "Если в тексте есть неоднозначность или противоречие — кратко опиши её в массиве "
    "clarification_needed. Отвечай только JSON по заданной схеме."
)

JSON_SCHEMA = {
    "type": "object",
    "properties": {
        **{k: {"type": "string"} for k in AI_DRAFT_FIELDS},
        "clarification_needed": {"type": "array", "items": {"type": "string"}},
    },
    "required": [*AI_DRAFT_FIELDS, "clarification_needed"],
    "additionalProperties": False,
}

_IIN_RE = re.compile(r"(?<!\d)\d{12}(?!\d)")
_PHONE_RE = re.compile(r"(?:\+?[78])[\s\-(]*\d{3}[\s\-)]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}")
_WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+")
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
_STOP = {
    "пациент", "пациента", "пациентка", "который", "которые", "также", "этого", "этот", "была", "было",
    "были", "есть", "нет", "при", "для", "после", "через", "около", "более", "менее", "очень",
}
GROUNDING_MIN_RATIO = 0.6
# Doctor's to-do phrases ("необходимо внести результаты осмотра") are intentions, not field content.
_META_RE = re.compile(
    r"\b(необходимо|нужно|надо|требуется|следует)\s+(внести|заполнить|указать|добавить|дописать)\b",
    re.IGNORECASE,
)
MAX_CLARIFICATIONS = 10


def _stems(text: str) -> set[str]:
    out: set[str] = set()
    for w in _WORD_RE.findall(text.lower().replace("ё", "е")):
        if len(w) < 4 or w in _STOP:
            continue
        out.add(w[:5])
    return out


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUM_RE.findall(text)}


def check_grounding(value: str, source_text: str) -> bool:
    """True when ``value`` is supported by ``source_text`` (no invented words or numbers)."""
    value = value.strip()
    if not value:
        return True
    if not _numbers(value) <= _numbers(source_text):
        return False
    out_stems = _stems(value)
    if not out_stems:
        return True
    src_stems = _stems(source_text)
    hits = sum(1 for s in out_stems if s in src_stems)
    return hits / len(out_stems) >= GROUNDING_MIN_RATIO


class _SlidingWindowLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, list[float]] = {}

    def allow(self, key: str, limit: int, window_sec: float = 60.0) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = [t for t in self._hits.get(key, []) if now - t < window_sec]
            if len(hits) >= max(1, limit):
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            if len(self._hits) > 5000:
                self._hits.clear()
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


ai_rate_limiter = _SlidingWindowLimiter()


class AIProtocolService:
    def __init__(
        self,
        settings: Optional[Settings] = None,
        provider: Optional[LLMProvider] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._provider = provider if provider is not None else build_provider(self._settings, transport)
        self._semaphore = asyncio.Semaphore(2)

    # --- status -------------------------------------------------------------------------------
    def _config_problem(self) -> Optional[str]:
        s = self._settings
        if not s.ai_enabled:
            return "AI-ассистент отключён на сервере (AI_ENABLED=false). Заполните протокол вручную."
        if self._provider is None:
            return "AI-провайдер не настроен на сервере. Заполните протокол вручную."
        provider_name = getattr(self._provider, "name", "")
        if provider_name in KEY_REQUIRED and not s.ai_api_key.strip():
            return "API-ключ AI-провайдера не задан на сервере. Заполните протокол вручную."
        return None

    def status(self) -> AIStatusResponse:
        problem = self._config_problem()
        return AIStatusResponse(
            enabled=self._settings.ai_enabled,
            configured=problem is None,
            provider=getattr(self._provider, "name", self._settings.ai_provider) or "none",
            model=getattr(self._provider, "model", "") or "",
            message=problem or "AI-ассистент готов. Результат — черновик, который врач проверяет и подтверждает.",
        )

    # --- main flow ----------------------------------------------------------------------------
    async def structure(self, *, protocol_type: str, source_text: str, rate_key: str) -> AIStructureResponse:
        problem = self._config_problem()
        if problem:
            code = "AI_DISABLED" if not self._settings.ai_enabled else "AI_NOT_CONFIGURED"
            raise AppError(problem, status_code=503, code=code)

        if len(source_text) > self._settings.ai_max_input_length:
            raise AppError(
                f"Текст заметок слишком длинный (максимум {self._settings.ai_max_input_length} символов).",
                status_code=413,
                code="AI_INPUT_TOO_LONG",
            )
        if _IIN_RE.search(source_text) or _PHONE_RE.search(source_text):
            raise AppError(
                "Удалите из заметок ИИН и номера телефонов: идентификаторы пациента не передаются в AI.",
                status_code=422,
                code="AI_PII_DETECTED",
            )
        if not ai_rate_limiter.allow(rate_key, self._settings.ai_rate_limit_per_minute):
            raise AppError(
                "Слишком много запросов к AI. Подождите минуту.",
                status_code=429,
                code="AI_RATE_LIMITED",
            )

        assert self._provider is not None
        type_label = PROTOCOL_TYPE_LABELS.get(protocol_type, PROTOCOL_TYPE_LABELS["consultation"])
        user_prompt = f"Тип протокола: {type_label}\nЗаметки врача:\n\"\"\"\n{source_text}\n\"\"\""

        started = time.monotonic()
        try:
            async with self._semaphore:
                raw = await self._provider.generate_json(
                    system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt, schema=JSON_SCHEMA
                )
        except LLMTimeoutError as exc:
            logger.warning("ai.structure.timeout", extra={"extra_data": {"provider": self._provider.name}})
            raise AppError(
                "AI-сервис не ответил вовремя. Повторите попытку или заполните протокол вручную.",
                status_code=504,
                code="AI_TIMEOUT",
            ) from exc
        except LLMProviderError as exc:
            logger.warning("ai.structure.provider_error", extra={"extra_data": {"provider": self._provider.name}})
            raise AppError(
                "AI-сервис временно недоступен. Заполните протокол вручную.",
                status_code=502,
                code="AI_PROVIDER_ERROR",
            ) from exc

        draft, clarifications = self._parse(raw)
        cleaned, removed = self._ground(draft, source_text)
        for field in removed:
            clarifications.append(
                f"Поле «{FIELD_LABELS[field]}» очищено: предложенный текст не найден в заметках врача."
            )
        logger.info(
            "ai.structure.ok",
            extra={
                "extra_data": {
                    "provider": self._provider.name,
                    "ms": int((time.monotonic() - started) * 1000),
                    "filled": sum(1 for f in AI_DRAFT_FIELDS if getattr(cleaned, f)),
                    "removed": len(removed),
                }
            },
        )
        return AIStructureResponse(
            draft=cleaned,
            clarification_needed=clarifications[:MAX_CLARIFICATIONS],
            removed_fields=removed,
            provider=self._provider.name,
            model=self._provider.model,
        )

    def _parse(self, raw: str) -> tuple[AIProtocolDraft, list[str]]:
        invalid = AppError(
            "AI вернул ответ в неверном формате. Повторите попытку или заполните протокол вручную.",
            status_code=502,
            code="AI_INVALID_RESPONSE",
        )
        if not isinstance(raw, str) or len(raw.encode("utf-8")) > self._settings.ai_max_output_bytes:
            raise invalid
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise invalid from exc
        if not isinstance(data, dict):
            raise invalid
        clar_raw = data.pop("clarification_needed", [])
        if not isinstance(clar_raw, list):
            clar_raw = []
        unknown = set(data) - set(AI_DRAFT_FIELDS)
        if unknown or not all(isinstance(data.get(f, ""), str) for f in AI_DRAFT_FIELDS):
            raise invalid
        try:
            draft = AIProtocolDraft.model_validate({f: data.get(f, "") for f in AI_DRAFT_FIELDS})
        except ValidationError as exc:
            raise invalid from exc
        clarifications = [str(c).strip()[:300] for c in clar_raw if isinstance(c, str) and c.strip()]
        return draft, clarifications

    @staticmethod
    def _ground(draft: AIProtocolDraft, source_text: str) -> tuple[AIProtocolDraft, list[str]]:
        values = draft.model_dump()
        removed: list[str] = []
        seen: set[str] = set()
        for field, value in values.items():
            value = value.strip()
            norm = " ".join(value.lower().split()).rstrip(".")
            # Unsupported by the doctor's text, or the same sentence copied into several fields
            # (small models do this) -> the field is cleared and reported, never guessed.
            if value and (not check_grounding(value, source_text) or norm in seen or _META_RE.search(value)):
                removed.append(field)
                value = ""
            elif value:
                seen.add(norm)
            values[field] = value
        return AIProtocolDraft.model_validate(values), removed


_service: Optional[AIProtocolService] = None


def get_ai_protocol_service() -> AIProtocolService:
    global _service
    if _service is None:
        _service = AIProtocolService()
    return _service


def reset_ai_protocol_service() -> None:
    global _service
    _service = None
    ai_rate_limiter.reset()
