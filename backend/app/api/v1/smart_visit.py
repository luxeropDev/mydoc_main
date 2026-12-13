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
from app.schemas.smart_visit import (
    SmartVisitCreateRequest,
    SmartVisitRecord,
    SmartVisitUpdateRequest,
)
from app.services.smart_visit_service import SmartVisitService, get_smart_visit_service

router = APIRouter(prefix="/smart-visit", tags=["Smart Visit (Local Killer Feature)"])


@router.get("", response_model=list[SmartVisitRecord])
async def list_smart_visits(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    appointment_id: Optional[int] = None,
    session: SessionContext = Depends(get_current_session),
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> list[SmartVisitRecord]:
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    items = service.list_records(
        branch_id=branch_id,
        patient_id=effective_patient_id,
        doctor_id=doctor_id,
        appointment_id=appointment_id,
    )
    if session.allowed_branch_ids:
        items = [r for r in items if r.branch_id in session.allowed_branch_ids]
    return items


@router.get("/{record_id}", response_model=SmartVisitRecord)
async def get_smart_visit(
    record_id: str,
    session: SessionContext = Depends(get_current_session),
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    record = service.get_record(record_id)
    assert_branch_access(session, record.branch_id)
    if session.role == "patient" and session.patient_id is not None and record.patient_id != session.patient_id:
        raise AppError(
            "Доступ к чужой анкете Smart Visit запрещён.",
            status_code=403,
            code="FORBIDDEN_PATIENT_DATA",
        )
    return record


@router.post("", response_model=SmartVisitRecord)
async def create_smart_visit(
    body: SmartVisitCreateRequest,
    session: SessionContext = Depends(get_current_session),
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    assert_branch_access(session, body.branch_id)
    if session.role == "patient" and session.patient_id is not None:
        if body.patient_id is not None and body.patient_id != session.patient_id:
            raise AppError(
                "Нельзя создать анкету Smart Visit от имени другого пациента.",
                status_code=403,
                code="FORBIDDEN_PATIENT_DATA",
            )
        body = body.model_copy(update={"patient_id": session.patient_id})
    return service.create_record(body)


@router.patch("/{record_id}", response_model=SmartVisitRecord)
async def update_smart_visit(
    record_id: str,
    body: SmartVisitUpdateRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    existing = service.get_record(record_id)
    assert_branch_access(session, existing.branch_id)
    return service.update_record(record_id, body)
