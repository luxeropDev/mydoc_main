from typing import Literal
from pydantic import BaseModel, Field, field_validator

AI_DRAFT_FIELDS = (
    "complaints",
    "anamnesis",
    "objective_exam",
    "examination_results",
    "doctor_conclusion",
    "recommendations",
)

ProtocolTypeCode = Literal["specialist", "ultrasound", "consultation", "certificate"]


class AIStructureRequest(BaseModel):
    protocol_type: ProtocolTypeCode = "consultation"
    # Upper bound is enforced again against AI_MAX_INPUT_LENGTH in the service (413).
    source_text: str = Field(..., min_length=1, max_length=50_000)

    @field_validator("source_text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Введите текст заметок (не менее 10 символов).")
        return v


class AIProtocolDraft(BaseModel):
    complaints: str = Field(default="", max_length=3000)
    anamnesis: str = Field(default="", max_length=3000)
    objective_exam: str = Field(default="", max_length=3000)
    examination_results: str = Field(default="", max_length=3000)
    doctor_conclusion: str = Field(default="", max_length=3000)
    recommendations: str = Field(default="", max_length=3000)


class AIStructureResponse(BaseModel):
    success: bool = True
    draft: AIProtocolDraft
    clarification_needed: list[str] = Field(default_factory=list)
    removed_fields: list[str] = Field(
        default_factory=list,
        description="Поля, очищенные проверкой: содержимое не подтверждается исходным текстом врача.",
    )
    ai_generated: bool = True
    status: Literal["draft"] = "draft"
    provider: str
    model: str
    notice: str = "Создано с помощью AI. Проверьте и подтвердите содержимое: AI не ставит диагнозы и не назначает лечение."


class AIStatusResponse(BaseModel):
    enabled: bool
    configured: bool
    provider: str
    model: str
    message: str
