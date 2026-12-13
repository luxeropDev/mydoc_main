import base64
import hashlib
import hmac
import json
import time
from typing import Literal, Optional
from fastapi import Depends, Header
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.exceptions import AppError

_revoked_tokens: set[str] = set()


class SessionContext(BaseModel):
    role: Literal["patient", "doctor"]
    display_name: str
    phone_masked: str
    patient_id: Optional[int] = None
    doctor_id: Optional[int] = None
    allowed_branch_ids: list[int] = Field(default_factory=list)
    demo_mode: bool = True
    exp: int


def _signing_key() -> bytes:
    settings = get_settings()
    if settings.session_secret.strip():
        return settings.session_secret.strip().encode("utf-8")
    # Derive deterministic dev secret from configured server settings (never exposed to clients)
    seed = f"mydoc-bff-dev:{settings.demo_patient_password}:{settings.demo_doctor_password}"
    return hashlib.sha256(seed.encode("utf-8")).digest()


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def issue_session_token(ctx: SessionContext) -> str:
    payload_bytes = json.dumps(ctx.model_dump(), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    sig = hmac.new(_signing_key(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return f"mdc1.{payload_b64}.{sig_b64}"


def revoke_session_token(token: str) -> None:
    clean = _extract_raw_token(token)
    if clean:
        _revoked_tokens.add(clean)


def _extract_raw_token(header_value: Optional[str]) -> Optional[str]:
    if not header_value:
        return None
    val = header_value.strip()
    if val.lower().startswith("bearer "):
        val = val[7:].strip()
    return val or None


def verify_session_token(token: Optional[str]) -> SessionContext:
    raw = _extract_raw_token(token)
    if not raw:
        raise AppError(
            "Требуется авторизация. Выполните вход в приложение.",
            status_code=401,
            code="UNAUTHORIZED",
        )
    if raw in _revoked_tokens:
        raise AppError(
            "Сессия завершена. Выполните вход повторно.",
            status_code=401,
            code="SESSION_REVOKED",
        )
    parts = raw.split(".")
    if len(parts) != 3 or parts[0] != "mdc1":
        raise AppError("Недействительный токен сессии.", status_code=401, code="INVALID_SESSION_TOKEN")

    _, payload_b64, sig_b64 = parts
    expected_sig = _b64url_encode(
        hmac.new(_signing_key(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise AppError("Подпись токена сессии недействительна.", status_code=401, code="INVALID_SESSION_TOKEN")

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        ctx = SessionContext.model_validate(payload)
    except Exception as exc:
        raise AppError("Повреждённый токен сессии.", status_code=401, code="INVALID_SESSION_TOKEN") from exc

    if ctx.exp <= int(time.time()):
        raise AppError("Срок действия сессии истёк. Войдите снова.", status_code=401, code="SESSION_EXPIRED")

    return ctx


async def get_current_session(
    authorization: Optional[str] = Header(default=None),
) -> SessionContext:
    return verify_session_token(authorization)


def require_role(*roles: Literal["patient", "doctor"]):
    async def _dependency(session: SessionContext = Depends(get_current_session)) -> SessionContext:
        if session.role not in roles:
            raise AppError(
                "Недостаточно прав для выполнения этого действия.",
                status_code=403,
                code="FORBIDDEN_ROLE",
            )
        return session

    return _dependency


def assert_branch_access(session: SessionContext, branch_id: Optional[int]) -> None:
    if branch_id is None:
        return
    if session.allowed_branch_ids and branch_id not in session.allowed_branch_ids:
        raise AppError(
            "Нет доступа к выбранному филиалу.",
            status_code=403,
            code="FORBIDDEN_BRANCH",
        )


def assert_patient_access(session: SessionContext, patient_id: Optional[int]) -> Optional[int]:
    """Ensures a patient session can ONLY access their own bound records.

    - Doctor sessions may query the requested patient_id (or None for branch-wide queries).
    - Patient sessions MUST have a bound session.patient_id; if it is missing (None),
      access to personal medical data is strictly denied (403).
    - Patient sessions can never request or override another patient's ID.
    """
    if session.role == "doctor":
        return patient_id
    if session.patient_id is None:
        raise AppError(
            "Сессия пациента не привязана к профилю пациента. Доступ к персональным медицинским данным запрещён.",
            status_code=403,
            code="PATIENT_IDENTITY_REQUIRED",
        )
    if patient_id is not None and patient_id != session.patient_id:
        raise AppError(
            "Доступ к данным другого пациента запрещён.",
            status_code=403,
            code="FORBIDDEN_PATIENT_DATA",
        )
    return session.patient_id


def assert_patient_owns_record(
    session: SessionContext,
    record_patient_id: Optional[int],
    resource_label: str = "медицинским данным",
) -> None:
    """Ensures a patient session owns a specific record fetched by ID."""
    if session.role == "doctor":
        return
    effective_patient_id = assert_patient_access(session, record_patient_id)
    if record_patient_id is None or record_patient_id != effective_patient_id:
        raise AppError(
            f"Доступ к чужим {resource_label} запрещён.",
            status_code=403,
            code="FORBIDDEN_PATIENT_DATA",
        )
