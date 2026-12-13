from typing import Optional
from fastapi import APIRouter, Depends

from app.core.security import (
    SessionContext,
    assert_branch_access,
    assert_patient_access,
    assert_patient_owns_record,
    get_current_session,
    require_role,
)
from app.schemas.protocol import (
    PROTOCOL_TEMPLATES,
    ProtocolCreateRequest,
    ProtocolRecord,
    ProtocolStatus,
    ProtocolUpdateRequest,
    TemplateCode,
)
from app.core.exceptions import AppError
from app.services.local_records_service import LocalRecordsService, get_local_records_service
from app.services.protocol_service import ProtocolService, get_protocol_service

router = APIRouter(prefix="/protocols", tags=["Protocols (Local, not synced to MyDoc)"])


def _notify_patient_if_completed(
    record: ProtocolRecord, previous_status: Optional[str], notifier: LocalRecordsService
) -> None:
    if record.status == "completed_local" and previous_status != "completed_local" and record.patient_id:
        notifier.notify(
            recipient_role="patient",
            recipient_id=record.patient_id,
            branch_id=record.branch_id,
            kind="protocol_ready",
            title="Готов протокол приёма",
            body=f"{record.template_type} от {record.visit_date}. Локальный протокол — не отправлен в MyDoc.",
            related_id=record.id,
        )


@router.get("/templates")
async def list_templates(_session: SessionContext = Depends(get_current_session)) -> dict:
    return {"data": PROTOCOL_TEMPLATES, "source_system": "local"}


@router.get("", response_model=list[ProtocolRecord])
async def list_protocols(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    status: Optional[ProtocolStatus] = None,
    template_code: Optional[TemplateCode] = None,
    session: SessionContext = Depends(get_current_session),
    service: ProtocolService = Depends(get_protocol_service),
) -> list[ProtocolRecord]:
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    if session.role == "patient":
        # Patients never see drafts: only protocols the doctor has completed.
        status = "completed_local"
    items = service.list_protocols(
        branch_id=branch_id,
        patient_id=effective_patient_id,
        doctor_id=doctor_id,
        status=status,
        template_code=template_code,
    )
    allowed = set(session.allowed_branch_ids)
    items = [p for p in items if p.branch_id in allowed]
    if session.role == "patient":
        items = [p for p in items if p.patient_id == effective_patient_id and p.status == "completed_local"]
    return items


@router.get("/{protocol_id}", response_model=ProtocolRecord)
async def get_protocol(
    protocol_id: str,
    session: SessionContext = Depends(get_current_session),
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    record = service.get_protocol(protocol_id)
    assert_branch_access(session, record.branch_id)
    assert_patient_owns_record(session, record.patient_id, "медицинским протоколам")
    if session.role == "patient" and record.status != "completed_local":
        raise AppError("Протокол ещё не завершён врачом.", status_code=404, code="PROTOCOL_NOT_FOUND")
    return record


@router.post("", response_model=ProtocolRecord)
async def create_protocol(
    body: ProtocolCreateRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: ProtocolService = Depends(get_protocol_service),
    notifier: LocalRecordsService = Depends(get_local_records_service),
) -> ProtocolRecord:
    assert_branch_access(session, body.branch_id, require_branch=True)
    if session.doctor_id is not None:
        # A doctor bound to a MyDoc user can only author protocols as themselves.
        body = body.model_copy(update={"doctor_id": session.doctor_id})
    record = service.create_protocol(body)
    _notify_patient_if_completed(record, None, notifier)
    return record


@router.put("/{protocol_id}", response_model=ProtocolRecord)
async def update_protocol(
    protocol_id: str,
    body: ProtocolUpdateRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: ProtocolService = Depends(get_protocol_service),
    notifier: LocalRecordsService = Depends(get_local_records_service),
) -> ProtocolRecord:
    existing = service.get_protocol(protocol_id)
    assert_branch_access(session, existing.branch_id, require_branch=True)
    if session.doctor_id is not None and existing.doctor_id not in (None, session.doctor_id):
        raise AppError("Редактировать протокол может только его автор.", status_code=403, code="FORBIDDEN_PROTOCOL")
    record = service.update_protocol(protocol_id, body)
    _notify_patient_if_completed(record, existing.status, notifier)
    return record
