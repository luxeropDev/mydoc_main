import base64
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import time
from typing import Literal, Optional
from fastapi import Depends, Header
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.services.sqlite_store import LocalSQLiteStore

logger = get_logger(__name__)

MIN_PRODUCTION_SECRET_LEN = 32
_INSECURE_SECRET_VALUES = {
    "changeme",
    "secret",
    "default",
    "dev-secret",
    "test-secret",
    "mydoc-secret",
    "replace-with-strong-random-session-secret",
}

# Process-local ephemeral signing key used ONLY in development/demo when SESSION_SECRET is unset.
# Completely decoupled from demo passwords and never exposed to clients or logs.
_DEV_EPHEMERAL_SECRET: bytes = secrets.token_bytes(32)
_dev_secret_warning_logged = False

_revocation_store: Optional[LocalSQLiteStore] = None
_revocation_store_path: Optional[Path] = None


class SessionContext(BaseModel):
    role: Literal["patient", "doctor"]
    display_name: str
    phone_masked: str
    patient_id: Optional[int] = None
    doctor_id: Optional[int] = None
    allowed_branch_ids: list[int] = Field(default_factory=list)
    demo_mode: bool = True
    exp: int
    jti: Optional[str] = None


def _is_weak_or_insecure_secret(secret: str, settings: Settings) -> Optional[str]:
    clean = secret.strip()
    if not clean:
        return "SESSION_SECRET is required in production."
    if len(clean) < MIN_PRODUCTION_SECRET_LEN:
        return f"SESSION_SECRET must be at least {MIN_PRODUCTION_SECRET_LEN} characters long in production."
    lowered = clean.lower()
    if lowered in _INSECURE_SECRET_VALUES or lowered.startswith("replace-with"):
        return "SESSION_SECRET uses a placeholder or insecure default value."
    if len(set(clean)) < 8:
        return "SESSION_SECRET has insufficient entropy."
    for pwd in (settings.demo_patient_password, settings.demo_doctor_password):
        pwd_clean = (pwd or "").strip()
        if pwd_clean and (clean == pwd_clean or pwd_clean in clean):
            return "SESSION_SECRET must not match or embed demo account passwords."
    return None


_PUBLIC_DEFAULT_DEMO_PASSWORDS = {"demo-patient-pass", "demo-doctor-pass", "change-me-local-only"}
MIN_PUBLIC_DEMO_PASSWORD_LEN = 12


def _validate_public_demo(cfg: Settings) -> None:
    """Public exposure (tunnel/VPS): only synthetic data may be reachable.

    Password-less quick login (DEMO_QUICK_LOGIN_ENABLED) is allowed here ONLY because this function also
    forces MYDOC_MODE=synthetic, an empty MyDoc token and a separate DB: a quick session can see
    fictional "(DEMO)" data and nothing else. Password logins still require strong, non-default passwords.
    """
    problems: list[str] = []
    if cfg.docs_effective:
        problems.append("API_DOCS_ENABLED must be false")
    if "*" in cfg.cors_origins_list:
        problems.append("wildcard CORS is forbidden")
    for name, pwd in (("DEMO_PATIENT_PASSWORD", cfg.demo_patient_password),
                      ("DEMO_DOCTOR_PASSWORD", cfg.demo_doctor_password)):
        clean = (pwd or "").strip()
        if clean.lower() in _PUBLIC_DEFAULT_DEMO_PASSWORDS or len(clean) < MIN_PUBLIC_DEMO_PASSWORD_LEN:
            problems.append(f"{name} must be a non-default password of at least {MIN_PUBLIC_DEMO_PASSWORD_LEN} chars")
    err = _is_weak_or_insecure_secret(cfg.session_secret, cfg)
    if err:
        problems.append(err)
    # Data isolation: a public BFF must not be able to reach real patients at all.
    if not cfg.is_synthetic_mydoc:
        problems.append("MYDOC_MODE must be 'synthetic' (no real MyDoc API behind a public URL)")
    if cfg.mydoc_api_token.strip():
        problems.append("MYDOC_API_TOKEN must be empty")
    if cfg.demo_patient_id is not None or cfg.demo_doctor_id is not None:
        problems.append("DEMO_PATIENT_ID / DEMO_DOCTOR_ID must be empty (real MIS ids)")
    storage = Path(cfg.local_storage_dir).expanduser().resolve()
    dev_storage = (Path(__file__).resolve().parents[2] / "data").resolve()
    if storage == dev_storage or Path(cfg.local_storage_dir).as_posix().rstrip("/") in {"./data", "data"}:
        problems.append("LOCAL_STORAGE_DIR must be a separate demo directory, not the developer DB (backend/data)")
    if problems:
        raise RuntimeError("Unsafe PUBLIC_DEMO configuration: " + "; ".join(problems))


def validate_security_config(settings: Optional[Settings] = None) -> None:
    """Fails fast if production / public-demo security configuration is missing or unsafe."""
    cfg = settings or get_settings()
    if cfg.public_demo:
        _validate_public_demo(cfg)
    if cfg.is_production:
        if cfg.demo_auth_enabled:
            raise RuntimeError("Unsafe production security configuration: DEMO_AUTH_ENABLED must not be true in production.")
        if "*" in cfg.cors_origins_list:
            raise RuntimeError("Unsafe production security configuration: wildcard CORS is forbidden in production.")
        err = _is_weak_or_insecure_secret(cfg.session_secret, cfg)
        if err:
            raise RuntimeError(f"Unsafe production security configuration: {err}")


def _signing_key(settings: Optional[Settings] = None) -> bytes:
    global _dev_secret_warning_logged
    cfg = settings or get_settings()
    secret = cfg.session_secret.strip()

    if cfg.is_production:
        validate_security_config(cfg)
        return hashlib.sha256(secret.encode("utf-8")).digest()

    if secret:
        if len(secret) < MIN_PRODUCTION_SECRET_LEN and not _dev_secret_warning_logged:
            logger.warning("SESSION_SECRET is shorter than recommended 32 characters (development mode).")
            _dev_secret_warning_logged = True
        return hashlib.sha256(secret.encode("utf-8")).digest()

    if not _dev_secret_warning_logged:
        logger.warning(
            "SESSION_SECRET is not set; using ephemeral development signing key (sessions reset on restart)."
        )
        _dev_secret_warning_logged = True
    return _DEV_EPHEMERAL_SECRET


def get_revocation_store(db_path: Optional[Path] = None) -> LocalSQLiteStore:
    global _revocation_store, _revocation_store_path
    target = db_path or (Path(get_settings().local_storage_dir) / "mydoc_local.db")
    if _revocation_store is None or _revocation_store_path != target:
        _revocation_store = LocalSQLiteStore(target)
        _revocation_store_path = target
    return _revocation_store


def reset_revocation_store(db_path: Optional[Path] = None) -> None:
    global _revocation_store, _revocation_store_path
    _revocation_store = None
    _revocation_store_path = None
    if db_path is not None:
        get_revocation_store(db_path)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def issue_session_token(ctx: SessionContext, *, settings: Optional[Settings] = None) -> str:
    payload_bytes = json.dumps(ctx.model_dump(), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    sig = hmac.new(_signing_key(settings), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return f"mdc1.{payload_b64}.{sig_b64}"


def revoke_session_token(token: str, *, db_path: Optional[Path] = None) -> None:
    clean = _extract_raw_token(token)
    if not clean:
        return
    now_ts = int(time.time())
    role = "unknown"
    subject = ""
    expires_at = now_ts + get_settings().session_ttl_sec

    parts = clean.split(".")
    if len(parts) == 3 and parts[0] == "mdc1":
        try:
            payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
            ctx = SessionContext.model_validate(payload)
            role = ctx.role
            if ctx.patient_id is not None:
                subject = f"patient:{ctx.patient_id}"
            elif ctx.doctor_id is not None:
                subject = f"doctor:{ctx.doctor_id}"
            else:
                subject = ctx.phone_masked
            expires_at = max(ctx.exp, now_ts + 1)
        except Exception:
            pass

    store = get_revocation_store(db_path)
    store.revoke_token(
        _hash_token(clean),
        role=role,
        subject=subject,
        expires_at=expires_at,
        revoked_at=now_ts,
    )
    store.purge_expired_revoked_tokens(now_ts)


def _extract_raw_token(header_value: Optional[str]) -> Optional[str]:
    if not header_value:
        return None
    val = header_value.strip()
    if val.lower().startswith("bearer "):
        val = val[7:].strip()
    return val or None


def verify_session_token(
    token: Optional[str],
    *,
    settings: Optional[Settings] = None,
    db_path: Optional[Path] = None,
) -> SessionContext:
    raw = _extract_raw_token(token)
    if not raw:
        raise AppError(
            "Требуется авторизация. Выполните вход в приложение.",
            status_code=401,
            code="UNAUTHORIZED",
        )
    parts = raw.split(".")
    if len(parts) != 3 or parts[0] != "mdc1":
        raise AppError("Недействительный токен сессии.", status_code=401, code="INVALID_SESSION_TOKEN")

    _, payload_b64, sig_b64 = parts
    expected_sig = _b64url_encode(
        hmac.new(_signing_key(settings), payload_b64.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise AppError("Подпись токена сессии недействительна.", status_code=401, code="INVALID_SESSION_TOKEN")

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        ctx = SessionContext.model_validate(payload)
    except Exception as exc:
        raise AppError("Повреждённый токен сессии.", status_code=401, code="INVALID_SESSION_TOKEN") from exc

    now_ts = int(time.time())
    if ctx.exp <= now_ts:
        raise AppError("Срок действия сессии истёк. Войдите снова.", status_code=401, code="SESSION_EXPIRED")

    store = get_revocation_store(db_path)
    if store.is_token_revoked(_hash_token(raw), now_ts=now_ts):
        raise AppError(
            "Сессия завершена. Выполните вход повторно.",
            status_code=401,
            code="SESSION_REVOKED",
        )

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


def assert_branch_access(
    session: Optional[SessionContext],
    branch_id: Optional[int],
    *,
    require_branch: bool = False,
) -> None:
    """Fail-closed branch authorization check.

    - Missing session context -> 401 UNAUTHORIZED.
    - Empty allowed_branch_ids -> 403 FORBIDDEN_BRANCH (never fail-open).
    - Missing branch_id when require_branch=True -> 403 FORBIDDEN_BRANCH.
    - Non-positive or unlisted branch_id -> 403 FORBIDDEN_BRANCH.
    """
    if session is None:
        raise AppError(
            "Требуется авторизация. Контекст сессии отсутствует.",
            status_code=401,
            code="UNAUTHORIZED",
        )
    if not session.allowed_branch_ids:
        raise AppError(
            "У текущей сессии нет разрешённых филиалов. Доступ запрещён.",
            status_code=403,
            code="FORBIDDEN_BRANCH",
        )
    if branch_id is None:
        if require_branch:
            raise AppError(
                "Не указан разрешённый филиал.",
                status_code=403,
                code="FORBIDDEN_BRANCH",
            )
        return
    if branch_id <= 0 or branch_id not in session.allowed_branch_ids:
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
