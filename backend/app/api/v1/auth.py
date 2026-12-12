from fastapi import APIRouter, Depends

from app.core.config import get_settings
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.schemas.auth import DemoLoginRequest, DemoSessionResponse
from app.services.auth_service import perform_demo_login
from app.utils.privacy import mask_phone

router = APIRouter(prefix="/auth", tags=["Auth (Demo Mode)"])


@router.get("/demo-hints")
async def get_demo_hints() -> dict:
    """Returns safe non-secret hints for Demo Mode login UI."""
    settings = get_settings()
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
    client: MyDocClient = Depends(get_mydoc_client),
) -> DemoSessionResponse:
    return await perform_demo_login(body, client)
