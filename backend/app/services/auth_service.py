import hmac
import time
import uuid
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.core.security import SessionContext, issue_session_token
from app.core.throttle import login_throttle
from app.integrations.mydoc_client import MyDocClient
from app.schemas.auth import DemoLoginRequest, DemoSessionResponse
from app.utils.privacy import mask_phone, normalize_phone_digits

logger = get_logger(__name__)

_GENERIC_AUTH_ERROR = "Неверные учётные данные для выбранной роли. Используйте тестовый Demo-аккаунт из конфигурации."


async def perform_demo_login(
    req: DemoLoginRequest, client: MyDocClient, client_ip: str = "unknown"
) -> DemoSessionResponse:
    settings = get_settings()
    if not settings.demo_auth_effective:
        raise AppError("Demo-авторизация отключена в конфигурации.", status_code=403, code="DEMO_AUTH_DISABLED")

    phone_digits = normalize_phone_digits(req.phone)
    if len(phone_digits) < 10:
        raise AppError(
            "Введите корректный номер телефона WhatsApp (например, +7 777 788 88 88).",
            status_code=422,
            code="INVALID_PHONE",
        )

    throttle_key = f"{client_ip}|{phone_digits}"
    wait = login_throttle.retry_after(throttle_key)
    if wait:
        logger.warning("auth.lockout", extra={"extra_data": {"role": req.role, "retry_after": wait}})
        raise AppError(
            "Слишком много неудачных попыток входа. Повторите позже.",
            status_code=429,
            code="LOGIN_RATE_LIMITED",
        )

    def _fail() -> AppError:
        login_throttle.record_failure(
            throttle_key, max_failures=settings.login_max_failures, window_sec=settings.login_lockout_sec
        )
        logger.warning("auth.login_failed", extra={"extra_data": {"role": req.role}})
        return AppError(_GENERIC_AUTH_ERROR, status_code=401, code="INVALID_CREDENTIALS")

    if req.role == "patient":
        expected_phone = normalize_phone_digits(settings.demo_patient_phone)
        expected_password = settings.demo_patient_password
        display_name = settings.demo_patient_name
        patient_id = settings.demo_patient_id
        doctor_id = None
        role_branches = settings.demo_patient_branches
    else:
        expected_phone = normalize_phone_digits(settings.demo_doctor_phone)
        expected_password = settings.demo_doctor_password
        display_name = settings.demo_doctor_name
        patient_id = None
        doctor_id = settings.demo_doctor_id
        role_branches = settings.demo_doctor_branches

    # Uniform failure for unknown phone / wrong password / missing password / disabled quick login:
    # callers cannot distinguish "account exists" from "wrong secret".
    phone_ok = bool(expected_phone) and hmac.compare_digest(phone_digits, expected_phone)
    if req.quick_demo and settings.quick_login_effective:
        creds_ok = phone_ok
    else:
        provided = (req.password or "").strip()
        pwd_ok = bool(expected_password) and bool(provided) and hmac.compare_digest(provided, expected_password)
        creds_ok = phone_ok and pwd_ok
    if not creds_ok:
        raise _fail()
    login_throttle.record_success(throttle_key)

    # Fetch allowed branch IDs from MyDoc if token is configured (best-effort)
    allowed_branch_ids: list[int] = []
    if settings.has_mydoc_token:
        try:
            branches_env = await client.get("branches", use_cache=True)
            if isinstance(branches_env.data, list):
                allowed_branch_ids = [
                    int(b["id"]) for b in branches_env.data if isinstance(b, dict) and b.get("id")
                ]
        except Exception:
            allowed_branch_ids = []
        # Narrow to the explicit per-role allowlist when configured (never widen).
        if role_branches:
            allowed_branch_ids = [b for b in allowed_branch_ids if b in set(role_branches)]

    logger.info("auth.login_ok", extra={"extra_data": {"role": req.role, "branches": len(allowed_branch_ids)}})
    exp = int(time.time()) + settings.session_ttl_sec
    masked = mask_phone(expected_phone) or "***"

    ctx = SessionContext(
        role=req.role,
        display_name=display_name,
        phone_masked=masked,
        patient_id=patient_id,
        doctor_id=doctor_id,
        allowed_branch_ids=allowed_branch_ids,
        demo_mode=True,
        exp=exp,
        jti=uuid.uuid4().hex,
    )
    token = issue_session_token(ctx)
    return DemoSessionResponse(
        demo_mode=True,
        role=ctx.role,
        display_name=ctx.display_name,
        phone_masked=ctx.phone_masked,
        patient_id=ctx.patient_id,
        doctor_id=ctx.doctor_id,
        allowed_branch_ids=ctx.allowed_branch_ids,
        session_token=token,
        expires_in_sec=settings.session_ttl_sec,
    )
