from typing import Literal, Optional
from pydantic import BaseModel, Field


class DemoLoginRequest(BaseModel):
    role: Literal["patient", "doctor"]
    phone: str = Field(..., min_length=5, max_length=32)
    password: Optional[str] = Field(default=None, max_length=128)
    quick_demo: bool = Field(
        default=False,
        description="Позволяет войти в демо-сессию без обязательной первичной регистрации.",
    )


class DemoSessionResponse(BaseModel):
    demo_mode: bool = True
    demo_notice: str = "Демонстрационная авторизация (официальный API авторизации MyDoc ещё не опубликован)."
    role: Literal["patient", "doctor"]
    display_name: str
    phone_masked: str
    patient_id: Optional[int] = None
    doctor_id: Optional[int] = None
    allowed_branch_ids: list[int] = Field(default_factory=list)
    session_token: str
    expires_in_sec: int = 86400
