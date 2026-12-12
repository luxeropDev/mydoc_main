from pathlib import Path
from typing import Optional
import uuid

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.schemas.smart_visit import (
    SmartVisitAnswers,
    SmartVisitCreateRequest,
    SmartVisitRecord,
    SmartVisitStructuredBrief,
    SmartVisitUpdateRequest,
)
from app.services.local_store import JsonFileStore
from app.utils.time_utils import format_almaty_datetime, now_almaty


def build_structured_brief(answers: SmartVisitAnswers) -> SmartVisitStructuredBrief:
    """Deterministic, safe structuring of patient pre-visit answers.

    Safety guarantees:
    - Never diagnoses or suggests medical conditions.
    - Never recommends treatments or dosages.
    - Preserves patient wording without dropping details.
    - Explicitly lists omitted fields under items_to_clarify for the doctor.
    """
    reason = answers.visit_reason.strip()
    symptoms = answers.symptoms_own_words.strip()
    duration = answers.duration.strip()
    triggers = answers.triggers_and_relief.strip()
    meds = answers.current_medications.strip()
    notes = answers.important_notes.strip()
    questions = answers.questions_for_doctor.strip()

    additional_parts: list[str] = []
    if triggers:
        additional_parts.append(f"Факторы влияния: {triggers}")
    if notes:
        additional_parts.append(f"Замечания пациента: {notes}")

    items_to_clarify: list[str] = []
    if not duration:
        items_to_clarify.append("Уточнить давность и динамику появления симптомов.")
    if not triggers:
        items_to_clarify.append("Уточнить факторы, усиливающие или облегчающие состояние.")
    if not meds:
        items_to_clarify.append("Уточнить принимаемые препараты, БАДы и возможные аллергии.")
    if not notes:
        items_to_clarify.append("Уточнить сопутствующие состояния и перенесённые ранее эпизоды.")
    if not questions:
        items_to_clarify.append("Спросить, есть ли у пациента дополнительные вопросы по плану обследования.")

    return SmartVisitStructuredBrief(
        reason_for_visit=reason or "Не указана пациентом до приёма",
        patient_complaints=symptoms or "Пациент не заполнил подробное описание жалоб",
        duration_summary=duration or "Длительность не указана",
        additional_context="\n".join(additional_parts) if additional_parts else "Дополнительные обстоятельства не указаны",
        reported_medications=meds or "Пациент не указал принимаемые препараты",
        questions_to_discuss=questions or "Вопросы к врачу не сформулированы заранее",
        items_to_clarify=items_to_clarify,
    )


class SmartVisitService:
    def __init__(self, storage_path: Optional[Path] = None) -> None:
        settings = get_settings()
        path = storage_path or (Path(settings.local_storage_dir) / "smart_visits.json")
        self._store = JsonFileStore(path)

    def list_records(
        self,
        *,
        branch_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        appointment_id: Optional[int] = None,
    ) -> list[SmartVisitRecord]:
        items = [SmartVisitRecord.model_validate(raw) for raw in self._store.read_all()]
        if branch_id is not None:
            items = [i for i in items if i.branch_id == branch_id]
        if patient_id is not None:
            items = [i for i in items if i.patient_id == patient_id]
        if doctor_id is not None:
            items = [i for i in items if i.doctor_id == doctor_id]
        if appointment_id is not None:
            items = [i for i in items if i.appointment_id == appointment_id]
        items.sort(key=lambda x: x.updated_at, reverse=True)
        return items

    def get_record(self, record_id: str) -> SmartVisitRecord:
        for raw in self._store.read_all():
            if raw.get("id") == record_id:
                return SmartVisitRecord.model_validate(raw)
        raise AppError("Smart Visit анкета не найдена.", status_code=404, code="SMART_VISIT_NOT_FOUND")

    def create_record(self, req: SmartVisitCreateRequest) -> SmartVisitRecord:
        now_str = format_almaty_datetime(now_almaty())
        brief = build_structured_brief(req.answers)
        record = SmartVisitRecord(
            id=f"sv-{uuid.uuid4().hex[:10]}",
            branch_id=req.branch_id,
            appointment_id=req.appointment_id,
            patient_id=req.patient_id,
            patient_name=req.patient_name.strip(),
            doctor_id=req.doctor_id,
            doctor_name=req.doctor_name,
            visit_date=req.visit_date,
            status="submitted",
            raw_answers=req.answers,
            brief=brief,
            doctor_notes="",
            synced_to_mydoc=False,
            created_at=now_str,
            updated_at=now_str,
        )
        items = self._store.read_all()
        items.append(record.model_dump())
        self._store.write_all(items)
        return record

    def update_record(self, record_id: str, req: SmartVisitUpdateRequest) -> SmartVisitRecord:
        items = self._store.read_all()
        for idx, raw in enumerate(items):
            if raw.get("id") == record_id:
                record = SmartVisitRecord.model_validate(raw)
                if req.brief is not None:
                    record.brief = req.brief
                if req.doctor_notes is not None:
                    record.doctor_notes = req.doctor_notes
                if req.status is not None:
                    record.status = req.status
                record.updated_at = format_almaty_datetime(now_almaty())
                items[idx] = record.model_dump()
                self._store.write_all(items)
                return record
        raise AppError("Smart Visit анкета не найдена.", status_code=404, code="SMART_VISIT_NOT_FOUND")


_smart_visit_service: Optional[SmartVisitService] = None


def get_smart_visit_service() -> SmartVisitService:
    global _smart_visit_service
    if _smart_visit_service is None:
        _smart_visit_service = SmartVisitService()
    return _smart_visit_service
