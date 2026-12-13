"""Local sections not available in MyDoc REST API v1.1 (lab results, documents, media, demo
payments, bonuses) and in-app notifications. All responses carry source_system='local'."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.core.exceptions import AppError
from app.core.security import (
    SessionContext,
    assert_branch_access,
    assert_patient_access,
    assert_patient_owns_record,
    get_current_session,
)
from app.services.local_records_service import DEMO_NOTICE, LocalRecordsService, get_local_records_service
from app.services.protocol_service import ProtocolService, get_protocol_service

router = APIRouter(tags=["Local sections (not in MyDoc API v1.1)"])

KIND_BY_SLUG = {
    "lab-results": "lab_result",
    "documents": "document",
    "media": "media",
    "payments": "payment",
    "bonuses": "bonus",
}
PATIENT_ONLY_KINDS = {"payment", "bonus"}  # finances are visible to the patient only


def _resolve_scope(session: SessionContext, branch_id: int, patient_id: Optional[int], kind: str) -> int:
    assert_branch_access(session, branch_id, require_branch=True)
    if session.role == "doctor":
        if kind in PATIENT_ONLY_KINDS:
            raise AppError("Финансовые данные пациента доступны только пациенту.", status_code=403, code="FORBIDDEN_ROLE")
        if patient_id is None:
            raise AppError("Укажите пациента.", status_code=422, code="VALIDATION_ERROR")
        return patient_id
    effective = assert_patient_access(session, patient_id)
    assert effective is not None
    return effective


def _protocol_documents(protocols: ProtocolService, patient_id: int, branch_id: int) -> list[dict]:
    docs = []
    for p in protocols.list_protocols(branch_id=branch_id, patient_id=patient_id, status="completed_local"):
        docs.append(
            {
                "id": f"protocol:{p.id}",
                "kind": "document",
                "branch_id": p.branch_id,
                "patient_id": p.patient_id,
                "appointment_id": p.appointment_id,
                "protocol_id": p.id,
                "title": f"{p.template_type} от {p.visit_date}",
                "category": "Протоколы",
                "status": "completed_local",
                "record_date": p.visit_date[:10],
                "amount": None,
                "payload": {"doctor_name": p.doctor_name, "disclaimer": p.disclaimer},
                "demo": False,
                "source_system": "local",
            }
        )
    return docs


@router.get("/records/{slug}")
async def list_local_records(
    slug: Literal["lab-results", "documents", "media", "payments", "bonuses"],
    branch_id: int = Query(..., gt=0),
    patient_id: Optional[int] = Query(default=None, gt=0),
    session: SessionContext = Depends(get_current_session),
    service: LocalRecordsService = Depends(get_local_records_service),
    protocols: ProtocolService = Depends(get_protocol_service),
) -> dict:
    kind = KIND_BY_SLUG[slug]
    pid = _resolve_scope(session, branch_id, patient_id, kind)
    items = service.list_records(kind, patient_id=pid, branch_id=branch_id)
    extra: dict = {}
    if kind == "document":
        items = _protocol_documents(protocols, pid, branch_id) + items
    if kind == "bonus":
        extra["balance"] = round(sum(float(i.get("amount") or 0) for i in items), 2)
    return {"data": items, **extra, "source_system": "local", "demo_notice": DEMO_NOTICE, "branch_id": branch_id}


def _load_owned_record(record_id: str, session: SessionContext, service: LocalRecordsService) -> dict:
    record = service.get_record(record_id)
    if record is None:
        raise AppError("Запись не найдена.", status_code=404, code="NOT_FOUND")
    assert_branch_access(session, record["branch_id"], require_branch=True)
    if session.role == "doctor" and record["kind"] in PATIENT_ONLY_KINDS:
        raise AppError("Финансовые данные пациента доступны только пациенту.", status_code=403, code="FORBIDDEN_ROLE")
    assert_patient_owns_record(session, record["patient_id"], "медицинским документам")
    return record


@router.get("/records/item/{record_id}")
async def get_local_record(
    record_id: str,
    session: SessionContext = Depends(get_current_session),
    service: LocalRecordsService = Depends(get_local_records_service),
) -> dict:
    return {"data": _load_owned_record(record_id, session, service), "source_system": "local", "demo_notice": DEMO_NOTICE}


@router.get("/records/media/{record_id}/file")
async def get_media_file(
    record_id: str,
    session: SessionContext = Depends(get_current_session),
    service: LocalRecordsService = Depends(get_local_records_service),
) -> FileResponse:
    record = _load_owned_record(record_id, session, service)
    if record["kind"] != "media":
        raise AppError("Запись не найдена.", status_code=404, code="NOT_FOUND")
    path = service.media_file_path(record)
    if path is None:
        raise AppError("Файл материала недоступен.", status_code=404, code="MEDIA_FILE_NOT_FOUND")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "private, no-store"})


def _recipient(session: SessionContext) -> tuple[str, str]:
    if session.role == "patient":
        pid = assert_patient_access(session, None)
        return "patient", str(pid)
    return "doctor", str(session.doctor_id or session.phone_masked)


@router.get("/notifications")
async def list_notifications(
    session: SessionContext = Depends(get_current_session),
    service: LocalRecordsService = Depends(get_local_records_service),
) -> dict:
    role, rid = _recipient(session)
    allowed = set(session.allowed_branch_ids)
    items = [
        n for n in service.store.list_notifications(recipient_role=role, recipient_id=rid)
        if n["branch_id"] in allowed
    ]
    return {
        "data": items,
        "unread": sum(1 for n in items if not n["is_read"]),
        "source_system": "local",
        "whatsapp_notice": "WhatsApp-уведомления (Green API) отправляет действующая МИС MyDoc. "
        "Из этого приложения WhatsApp не отправляется: интеграция не подключена.",
    }


class MarkReadRequest(BaseModel):
    ids: Optional[list[str]] = Field(default=None, max_length=200)


@router.post("/notifications/read")
async def mark_notifications_read(
    body: MarkReadRequest,
    session: SessionContext = Depends(get_current_session),
    service: LocalRecordsService = Depends(get_local_records_service),
) -> dict:
    role, rid = _recipient(session)
    updated = service.store.mark_notifications_read(recipient_role=role, recipient_id=rid, ids=body.ids)
    return {"ok": True, "updated": updated}
