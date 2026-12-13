import hmac
import time
import uuid
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient
from app.schemas.auth import DemoLoginRequest, DemoSessionResponse
from app.utils.privacy import mask_phone, normalize_phone_digits

_GENERIC_AUTH_ERROR = "Неверные учётные данные для выбранной роли. Используйте тестовый Demo-аккаунт из конфигурации."


async def perform_demo_login(req: DemoLoginRequest, client: MyDocClient) -> DemoSessionResponse:
    settings = get_settings()
    if not settings.demo_auth_enabled:
        raise AppError("Demo-авторизация отключена в конфигурации.", status_code=403, code="DEMO_AUTH_DISABLED")

    phone_digits = normalize_phone_digits(req.phone)
    if len(phone_digits) < 10:
        raise AppError(
            "Введите корректный номер телефона WhatsApp (например, +7 777 788 88 88).",
            status_code=422,
            code="INVALID_PHONE",
        )

    if req.role == "patient":
        expected_phone = normalize_phone_digits(settings.demo_patient_phone)
        expected_password = settings.demo_patient_password
        display_name = settings.demo_patient_name
        patient_id = settings.demo_patient_id
        doctor_id = None
    else:
        expected_phone = normalize_phone_digits(settings.demo_doctor_phone)
        expected_password = settings.demo_doctor_password
        display_name = settings.demo_doctor_name
        patient_id = None
        doctor_id = settings.demo_doctor_id

    # Strict credential verification against backend-configured demo accounts.
    # Reject unknown phones and cross-role logins without revealing whether a user exists.
    if not expected_phone or not hmac.compare_digest(phone_digits, expected_phone):
        raise AppError(_GENERIC_AUTH_ERROR, status_code=401, code="INVALID_CREDENTIALS")

    if not req.quick_demo:
        provided_password = (req.password or "").strip()
        if not provided_password:
            raise AppError(
                "Введите пароль для демонстрационного аккаунта или воспользуйтесь быстрым Demo-входом.",
                status_code=422,
                code="INVALID_CREDENTIALS",
            )
        if not hmac.compare_digest(provided_password, expected_password):
            raise AppError(_GENERIC_AUTH_ERROR, status_code=401, code="INVALID_CREDENTIALS")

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
