from typing import Literal, Optional
from pydantic import BaseModel, Field

LOCAL_PROTOCOL_DISCLAIMER = "Локальный демонстрационный протокол — не отправлен в MyDoc"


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
    status: Literal["draft", "prepared", "completed"] = "draft"
    fields: ProtocolFields = Field(default_factory=ProtocolFields)


class ProtocolUpdateRequest(BaseModel):
    template_type: Optional[str] = Field(default=None, max_length=120)
    status: Optional[Literal["draft", "prepared", "completed"]] = None
    fields: Optional[ProtocolFields] = None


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
    status: Literal["draft", "prepared", "completed"] = "draft"
    fields: ProtocolFields
    synced_to_mydoc: bool = False
    disclaimer: str = LOCAL_PROTOCOL_DISCLAIMER
    created_at: str
    updated_at: str
