from fastapi import APIRouter, Depends

from app.core.security import SessionContext, require_role
from app.schemas.ai import AIStatusResponse, AIStructureRequest, AIStructureResponse
from app.services.ai.protocol_service import AIProtocolService, get_ai_protocol_service

router = APIRouter(prefix="/ai", tags=["MyDoc AI — Protocol Assistant (doctor only)"])


@router.get("/status", response_model=AIStatusResponse)
async def ai_status(
    _session: SessionContext = Depends(require_role("doctor")),
    service: AIProtocolService = Depends(get_ai_protocol_service),
) -> AIStatusResponse:
    return service.status()


@router.post("/protocol/structure", response_model=AIStructureResponse)
async def structure_protocol(
    body: AIStructureRequest,
    session: SessionContext = Depends(require_role("doctor")),
    service: AIProtocolService = Depends(get_ai_protocol_service),
) -> AIStructureResponse:
    """Returns an AI-assisted DRAFT only. Nothing is persisted, signed or sent to MyDoc here."""
    rate_key = f"doctor:{session.doctor_id or session.phone_masked}"
    return await service.structure(
        protocol_type=body.protocol_type,
        source_text=body.source_text,
        rate_key=rate_key,
    )
