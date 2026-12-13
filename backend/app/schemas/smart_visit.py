from typing import Literal, Optional
from pydantic import BaseModel, Field


class SmartVisitAnswers(BaseModel):
    visit_reason: str = Field(default="", max_length=500, description="Причина обращения")
    symptoms_own_words: str = Field(default="", max_length=2000, description="Что беспокоит своими словами")
    duration: str = Field(default="", max_length=300, description="Как давно возникла проблема")
    triggers_and_relief: str = Field(default="", max_length=1000, description="Что усиливает или облегчает симптомы")
    current_medications: str = Field(default="", max_length=1000, description="Какие лекарства/средства уже используются")
    important_notes: str = Field(default="", max_length=1000, description="Важные замечания (аллергии, хронические факторы и т.д.)")
    questions_for_doctor: str = Field(default="", max_length=1000, description="Вопросы к врачу")


class SmartVisitCreateRequest(BaseModel):
    branch_id: int = Field(..., gt=0)
    appointment_id: Optional[int] = None
    patient_id: Optional[int] = None
    patient_name: str = Field(..., min_length=1, max_length=200)
    doctor_id: Optional[int] = None
    doctor_name: Optional[str] = None
    visit_date: Optional[str] = None
    answers: SmartVisitAnswers


class SmartVisitStructuredBrief(BaseModel):
    reason_for_visit: str
    patient_complaints: str
    duration_summary: str
    additional_context: str
    reported_medications: str
    questions_to_discuss: str
    items_to_clarify: list[str] = Field(default_factory=list)


class SmartVisitUpdateRequest(BaseModel):
    brief: Optional[SmartVisitStructuredBrief] = None
    doctor_notes: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[Literal["submitted", "reviewed", "confirmed"]] = None


class SmartVisitRecord(BaseModel):
    id: str
    branch_id: int
    appointment_id: Optional[int] = None
    patient_id: Optional[int] = None
    patient_name: str
    doctor_id: Optional[int] = None
    doctor_name: Optional[str] = None
    visit_date: Optional[str] = None
    status: Literal["submitted", "reviewed", "confirmed"] = "submitted"
    raw_answers: SmartVisitAnswers
    brief: SmartVisitStructuredBrief
    doctor_notes: str = ""
    auto_generated_notice: str = (
        "Черновик сформирован детерминированным клиническим структуризатором жалоб (Privacy-by-Design, без передачи данных во внешние LLM). "
        "Не является диагнозом или назначением и требует обязательной проверки врачом."
    )
    synced_to_mydoc: bool = False
    created_at: str
    updated_at: str
