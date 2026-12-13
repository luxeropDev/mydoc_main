from typing import Optional
from fastapi import APIRouter, Depends, Header, Request

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import SessionContext, get_current_session, revoke_session_token
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.schemas.auth import DemoLoginRequest, DemoSessionResponse
from app.services.auth_service import perform_demo_login
from app.utils.privacy import mask_phone

router = APIRouter(prefix="/auth", tags=["Auth (Demo Mode)"])


@router.get("/demo-hints")
async def get_demo_hints() -> dict:
    """Returns safe non-secret hints for Demo Mode login UI."""
    settings = get_settings()
    if not settings.demo_auth_effective:
        raise AppError("Не найдено.", status_code=404, code="NOT_FOUND")
    return {
        "demo_mode": True,
        "notice": "Официальный API авторизации MyDoc пока недоступен. Используется безопасный Demo Mode без обязательной регистрации.",
        "roles": [
            {
                "role": "patient",
                "label": "Пациент",
                "phone_hint": mask_phone(settings.demo_patient_phone),
                "display_name": settings.demo_patient_name,
            },
            {
                "role": "doctor",
                "label": "Врач",
                "phone_hint": mask_phone(settings.demo_doctor_phone),
                "display_name": settings.demo_doctor_name,
            },
        ],
    }


@router.post("/demo-login", response_model=DemoSessionResponse)
async def demo_login(
    body: DemoLoginRequest,
    request: Request,
    client: MyDocClient = Depends(get_mydoc_client),
) -> DemoSessionResponse:
    ip = request.client.host if request.client else "unknown"
    return await perform_demo_login(body, client, ip)


@router.get("/me", response_model=SessionContext)
async def get_me(session: SessionContext = Depends(get_current_session)) -> SessionContext:
    return session


@router.post("/logout")
async def logout(
    authorization: Optional[str] = Header(default=None),
    _session: SessionContext = Depends(get_current_session),
) -> dict:
    if authorization:
        revoke_session_token(authorization)
    return {"ok": True, "message": "Сессия завершена."}
