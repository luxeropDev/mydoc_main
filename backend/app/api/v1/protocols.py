from typing import Optional
from fastapi import APIRouter, Depends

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
    service: ProtocolService = Depends(get_protocol_service),
) -> list[ProtocolRecord]:
    return service.list_protocols(branch_id=branch_id, patient_id=patient_id, doctor_id=doctor_id)


@router.get("/{protocol_id}", response_model=ProtocolRecord)
async def get_protocol(
    protocol_id: str,
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    return service.get_protocol(protocol_id)


@router.post("", response_model=ProtocolRecord)
async def create_protocol(
    body: ProtocolCreateRequest,
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    return service.create_protocol(body)


@router.put("/{protocol_id}", response_model=ProtocolRecord)
async def update_protocol(
    protocol_id: str,
    body: ProtocolUpdateRequest,
    service: ProtocolService = Depends(get_protocol_service),
) -> ProtocolRecord:
    return service.update_protocol(protocol_id, body)
