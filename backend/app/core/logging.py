import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

SENSITIVE_KEYS = {
    "authorization",
    "token",
    "mydoc_api_token",
    "password",
    "pass",
    "secret",
    "iin",
    "cl_iin",
    "passport",
    "cl_passport",
    "phone",
    "cl_phone",
}

_PHONE_RE = re.compile(r"\+?\d[\d\s\-]{9,15}")
_IIN_RE = re.compile(r"\b\d{12}\b")


def redact_value(key: str, value: Any) -> Any:
    lower_key = key.lower()
    if any(s in lower_key for s in SENSITIVE_KEYS):
        return "***REDACTED***"
    if isinstance(value, dict):
        return {k: redact_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(key, item) for item in value]
    if isinstance(value, str):
        masked = _IIN_RE.sub("***IIN***", value)
        masked = _PHONE_RE.sub("***PHONE***", masked)
        return masked
    return value


class StructuredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": redact_value("msg", record.getMessage()),
        }
        extra = getattr(record, "extra_data", None)
        if isinstance(extra, dict):
            payload["data"] = redact_value("data", extra)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


_SENSITIVE_QUERY_RE = re.compile(
    r"(?i)([?&](?:phone|iin|fio|cl_phone|cl_iin|cl_name|cl_passport|token|password)=)[^&\s]*"
)


def redact_url(path: str) -> str:
    """Masks sensitive query parameters (phone, IIN, full name…) in request paths."""
    return _SENSITIVE_QUERY_RE.sub(r"\1***", path)


class AccessLogRedactFilter(logging.Filter):
    """uvicorn.access logs the full request line, e.g. GET /api/v1/patients?phone=7777...:
    query values identifying a patient must never reach the logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str):
            record.args = (*args[:2], redact_url(args[2]), *args[3:])
        return True


def setup_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    access = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, AccessLogRedactFilter) for f in access.filters):
        access.addFilter(AccessLogRedactFilter())
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
