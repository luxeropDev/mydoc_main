from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator

LOCAL_PROTOCOL_DISCLAIMER = "Локальный протокол — не отправлен в MyDoc"

# Local protocol lifecycle. 'completed' is the legacy name of 'completed_local' (still accepted on input).
ProtocolStatus = Literal["draft", "prepared", "completed_local"]
SyncStatus = Literal["not_synced"]
TemplateCode = Literal["specialist", "ultrasound", "consultation", "certificate"]


def _normalize_status(v: Any) -> Any:
    return "completed_local" if v == "completed" else v


# Template catalogue (TZ §4.6: specialists, ultrasound, consultations, certificates).
# All templates share one field set; labels/visibility differ per template.
PROTOCOL_TEMPLATES: list[dict[str, Any]] = [
    {
        "code": "consultation",
        "label": "Консультативный приём",
        "fields": {
            "complaints": "Жалобы",
            "anamnesis": "Анамнез",
            "objective_exam": "Объективный осмотр",
            "results": "Результаты обследований",
            "conclusion": "Заключение врача",
            "recommendations": "Рекомендации",
            "follow_up": "Повторный визит",
        },
    },
    {
        "code": "specialist",
        "label": "Протокол специалиста",
        "fields": {
            "complaints": "Жалобы",
            "anamnesis": "Анамнез заболевания и жизни",
            "objective_exam": "Локальный / объективный статус",
            "results": "Результаты обследований",
            "conclusion": "Заключение специалиста",
            "recommendations": "Назначения и рекомендации",
            "follow_up": "Контрольный осмотр",
        },
    },
    {
        "code": "ultrasound",
        "label": "Протокол УЗИ",
        "fields": {
            "complaints": "Показания к исследованию",
            "objective_exam": "Описание исследования",
            "results": "Измерения и находки",
            "conclusion": "Заключение УЗИ",
            "recommendations": "Рекомендации",
        },
    },
    {
        "code": "certificate",
        "label": "Справка",
        "fields": {
            "conclusion": "Текст справки",
            "recommendations": "Рекомендации / ограничения",
            "follow_up": "Срок действия",
        },
    },
]
TEMPLATE_LABELS = {t["code"]: t["label"] for t in PROTOCOL_TEMPLATES}
_LABEL_TO_CODE = {t["label"]: t["code"] for t in PROTOCOL_TEMPLATES}
# Legacy labels used by older builds of the app.
_LABEL_TO_CODE.update(
    {
        "УЗИ брюшной полости": "ultrasound",
        "Первичный осмотр": "specialist",
        "Справка / заключение": "certificate",
    }
)


def template_code_for(label: Optional[str]) -> str:
    return _LABEL_TO_CODE.get((label or "").strip(), "consultation")


class ProtocolFields(BaseModel):
    complaints: str = Field(default="", max_length=3000)
    anamnesis: str = Field(default="", max_length=3000)
    objective_exam: str = Field(default="", max_length=3000)
    results: str = Field(default="", max_length=3000)
    conclusion: str = Field(default="", max_length=3000)
    recommendations: str = Field(default="", max_length=3000)
    follow_up: str = Field(default="", max_length=1500)


class ProtocolCreateRequest(BaseModel):
    branch_id: int = Field(..., gt=0)
    appointment_id: Optional[int] = None
    smart_visit_id: Optional[str] = None
    patient_id: Optional[int] = None
    patient_name: str = Field(..., min_length=1, max_length=200)
    doctor_id: Optional[int] = None
    doctor_name: str = Field(..., min_length=1, max_length=200)
    visit_date: str = Field(..., min_length=8, max_length=32)
    template_type: str = Field(default="Консультативный приём", max_length=120)
    template_code: Optional[TemplateCode] = None
    status: ProtocolStatus = "draft"
    ai_assisted: bool = False
    fields: ProtocolFields = Field(default_factory=ProtocolFields)

    @field_validator("status", mode="before")
    @classmethod
    def _norm_status(cls, v: Any) -> Any:
        return _normalize_status(v)


class ProtocolUpdateRequest(BaseModel):
    template_type: Optional[str] = Field(default=None, max_length=120)
    template_code: Optional[TemplateCode] = None
    status: Optional[ProtocolStatus] = None
    ai_assisted: Optional[bool] = None
    fields: Optional[ProtocolFields] = None

    @field_validator("status", mode="before")
    @classmethod
    def _norm_status(cls, v: Any) -> Any:
        return _normalize_status(v)


class ProtocolRecord(BaseModel):
    id: str
    branch_id: int
    appointment_id: Optional[int] = None
    smart_visit_id: Optional[str] = None
    patient_id: Optional[int] = None
    patient_name: str
    doctor_id: Optional[int] = None
    doctor_name: str
    visit_date: str
    template_type: str
    template_code: TemplateCode = "consultation"
    status: ProtocolStatus = "draft"
    sync_status: SyncStatus = "not_synced"
    ai_assisted: bool = False
    fields: ProtocolFields
    synced_to_mydoc: bool = False
    source_system: Literal["local"] = "local"
    disclaimer: str = LOCAL_PROTOCOL_DISCLAIMER
    created_at: str
    updated_at: str

    @field_validator("status", mode="before")
    @classmethod
    def _norm_status(cls, v: Any) -> Any:
        return _normalize_status(v)
