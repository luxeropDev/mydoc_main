from typing import Optional
from fastapi import APIRouter, Depends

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
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> list[SmartVisitRecord]:
    return service.list_records(
        branch_id=branch_id,
        patient_id=patient_id,
        doctor_id=doctor_id,
        appointment_id=appointment_id,
    )


@router.get("/{record_id}", response_model=SmartVisitRecord)
async def get_smart_visit(
    record_id: str,
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    return service.get_record(record_id)


@router.post("", response_model=SmartVisitRecord)
async def create_smart_visit(
    body: SmartVisitCreateRequest,
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    return service.create_record(body)


@router.patch("/{record_id}", response_model=SmartVisitRecord)
async def update_smart_visit(
    record_id: str,
    body: SmartVisitUpdateRequest,
    service: SmartVisitService = Depends(get_smart_visit_service),
) -> SmartVisitRecord:
    return service.update_record(record_id, body)
