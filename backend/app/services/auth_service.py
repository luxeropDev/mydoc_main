import time
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient
from app.schemas.auth import DemoLoginRequest, DemoSessionResponse
from app.utils.privacy import mask_phone, normalize_phone_digits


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
    masked = mask_phone(phone_digits) or "***"

    if req.role == "patient":
        expected_phone = normalize_phone_digits(settings.demo_patient_phone)
        if not req.quick_demo:
            if not req.password or len(req.password.strip()) < 3:
                raise AppError(
                    "Введите пароль или воспользуйтесь быстрым Demo-входом.",
                    status_code=422,
                    code="INVALID_CREDENTIALS",
                )
            if phone_digits == expected_phone and req.password != settings.demo_patient_password:
                raise AppError(
                    "Неверный пароль для тестовой учётной записи пациента.",
                    status_code=401,
                    code="INVALID_CREDENTIALS",
                )

        ctx = SessionContext(
            role="patient",
            display_name=settings.demo_patient_name,
            phone_masked=masked,
            patient_id=settings.demo_patient_id,
            doctor_id=None,
            allowed_branch_ids=allowed_branch_ids,
            demo_mode=True,
            exp=exp,
        )
        token = issue_session_token(ctx)
        return DemoSessionResponse(
            demo_mode=True,
            role="patient",
            display_name=ctx.display_name,
            phone_masked=ctx.phone_masked,
            patient_id=ctx.patient_id,
            doctor_id=None,
            allowed_branch_ids=ctx.allowed_branch_ids,
            session_token=token,
            expires_in_sec=settings.session_ttl_sec,
        )

    # Doctor role
    expected_doc_phone = normalize_phone_digits(settings.demo_doctor_phone)
    if not req.quick_demo:
        if not req.password or len(req.password.strip()) < 3:
            raise AppError(
                "Введите пароль врача или одноразовый код (Demo).",
                status_code=422,
                code="INVALID_CREDENTIALS",
            )
        if phone_digits == expected_doc_phone and req.password != settings.demo_doctor_password:
            raise AppError(
                "Неверный пароль для тестовой учётной записи врача.",
                status_code=401,
                code="INVALID_CREDENTIALS",
            )

    ctx = SessionContext(
        role="doctor",
        display_name=settings.demo_doctor_name,
        phone_masked=masked,
        patient_id=None,
        doctor_id=settings.demo_doctor_id,
        allowed_branch_ids=allowed_branch_ids,
        demo_mode=True,
        exp=exp,
    )
    token = issue_session_token(ctx)
    return DemoSessionResponse(
        demo_mode=True,
        role="doctor",
        display_name=ctx.display_name,
        phone_masked=ctx.phone_masked,
        patient_id=None,
        doctor_id=ctx.doctor_id,
        allowed_branch_ids=ctx.allowed_branch_ids,
        session_token=token,
        expires_in_sec=settings.session_ttl_sec,
    )
