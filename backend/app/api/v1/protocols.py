from typing import Optional
from fastapi import APIRouter, Depends

from app.core.exceptions import AppError
from app.core.security import (
    SessionContext,
    assert_branch_access,
    assert_patient_access,
    get_current_session,
    require_role,
)
from app.schemas.protocol import (
    ProtocolCreateRequest,
    ProtocolRecord,
    ProtocolUpdateRequest,
)
from app.services.protocol_service import ProtocolService, get_protocol_service

router = APIRouter(prefix="/protocols", tags=["Protocols (Local Demo Only)"])


@router.get("", response_model=list[ProtocolRecord])
async def list_protocols(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    session: SessionContext = Depends(get_current_session),
    service: ProtocolService = Depends(get_protocol_service),
) -> list[ProtocolRecord]:
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    items = service.list_protocols(
        branch_id=branch_id,
        patient_id=effective_patient_id,
        doctor_id=doctor_id,
    )
    if session.allowed_branch_ids:
        items = [p for p in items if p.branch_id in session.allowed_branch_ids]
    if session.role == "patient":
        # Patients should only see non-draft protocols or their own records
        if session.patient_id is not None:
            items = [p for p in items if p.patient_id == session.patient_id]
    return items


@router.get("/{protocol_id}", response_model=ProtocolRecord)
async def get_protocol(
    protocol_id: str,
    session: SessionContext = Depends(get_current_session),
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    record = service.get_protocol(protocol_id)
    assert_branch_access(session, record.branch_id)
    if session.role == "patient":
        if session.patient_id is not None and record.patient_id != session.patient_id:
            raise AppError(
                "Доступ к чужому медицинскому протоколу запрещён.",
                status_code=403,
                code="FORBIDDEN_PATIENT_DATA",
            )
    return record


@router.post("", response_model=ProtocolRecord)
async def create_protocol(
    body: ProtocolCreateRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    assert_branch_access(session, body.branch_id)
    return service.create_protocol(body)


@router.put("/{protocol_id}", response_model=ProtocolRecord)
async def update_protocol(
    protocol_id: str,
    body: ProtocolUpdateRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    existing = service.get_protocol(protocol_id)
    assert_branch_access(session, existing.branch_id)
    return service.update_protocol(protocol_id, body)
