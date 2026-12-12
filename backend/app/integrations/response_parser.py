from dataclasses import dataclass
from typing import Any, Optional

from app.core.exceptions import (
    MyDocAuthError,
    MyDocBusinessError,
    MyDocForbiddenError,
    MyDocNotFoundError,
    MyDocRateLimitError,
    MyDocUpstreamError,
)


@dataclass
class MyDocEnvelope:
    is_success: bool
    data: Any
    pagination: Optional[dict[str, Any]]
    error: Optional[str]


def _classify_business_error(error_text: str) -> tuple[str, int]:
    lower = error_text.lower()
    if "уже занято" in lower or "занят" in lower:
        return "SLOT_ALREADY_TAKEN", 409
    if "нет подходящего окна" in lower or "время недоступно" in lower:
        return "NO_SUITABLE_WINDOW", 409
    if "чёрном списке" in lower or "черном списке" in lower:
        return "PATIENT_BLACKLISTED", 403
    if "онлайн-записи" in lower and "нет доступа" in lower:
        return "NO_ONLINE_ACCESS", 403
    if "источник" in lower and ("недоступен" in lower or "не найден" in lower):
        return "INVALID_SOURCE", 422
    if "не найден" in lower or "не найдены" in lower:
        return "MYDOC_NOT_FOUND", 404
    if "нет прав" in lower:
        return "MYDOC_FORBIDDEN", 403
    return "MYDOC_BUSINESS_ERROR", 422


def parse_mydoc_response(status_code: int, payload: Any) -> MyDocEnvelope:
    """Strictly parse MyDoc standard envelope {IsSuccess, Error, Data, Pagination}."""
    if status_code == 401:
        raise MyDocAuthError("Неверный или отсутствующий токен MyDoc API.")
    if status_code == 403:
        err = payload.get("Error") if isinstance(payload, dict) else None
        raise MyDocForbiddenError(err or "У подписчика нет доступа к запрошенному филиалу.")
    if status_code == 429:
        raise MyDocRateLimitError()
    if status_code >= 500:
        raise MyDocUpstreamError("Внутренняя ошибка сервера MyDoc. Попробуйте позже.")

    if not isinstance(payload, dict):
        if status_code == 404:
            raise MyDocNotFoundError()
        raise MyDocUpstreamError("Некорректный формат ответа от MyDoc API.")

    is_success = payload.get("IsSuccess")
    error_text = payload.get("Error")
    data = payload.get("Data")
    pagination = payload.get("Pagination")

    if status_code == 404:
        raise MyDocNotFoundError(error_text or "Ресурс или данные не найдены в MyDoc.")

    if is_success is False:
        message = str(error_text or "MyDoc вернул ошибку при обработке запроса.")
        code, mapped_status = _classify_business_error(message)
        raise MyDocBusinessError(message=message, code=code, status_code=mapped_status)

    if is_success is not True:
        raise MyDocUpstreamError("Ответ MyDoc API не содержит обязательного поля IsSuccess.")

    return MyDocEnvelope(
        is_success=True,
        data=data,
        pagination=pagination if isinstance(pagination, dict) else None,
        error=None,
    )
