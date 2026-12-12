from pathlib import Path
from typing import Optional
import uuid

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.schemas.protocol import (
    LOCAL_PROTOCOL_DISCLAIMER,
    ProtocolCreateRequest,
    ProtocolRecord,
    ProtocolUpdateRequest,
)
from app.services.local_store import JsonFileStore
from app.utils.time_utils import format_almaty_datetime, now_almaty


class ProtocolService:
    def __init__(self, storage_path: Optional[Path] = None) -> None:
        settings = get_settings()
        path = storage_path or (Path(settings.local_storage_dir) / "local_protocols.json")
        self._store = JsonFileStore(path)

    def list_protocols(
        self,
        *,
        branch_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
    ) -> list[ProtocolRecord]:
        items = [ProtocolRecord.model_validate(raw) for raw in self._store.read_all()]
        if branch_id is not None:
            items = [p for p in items if p.branch_id == branch_id]
        if patient_id is not None:
            items = [p for p in items if p.patient_id == patient_id]
        if doctor_id is not None:
            items = [p for p in items if p.doctor_id == doctor_id]
        items.sort(key=lambda x: x.updated_at, reverse=True)
        return items

    def get_protocol(self, protocol_id: str) -> ProtocolRecord:
        for raw in self._store.read_all():
            if raw.get("id") == protocol_id:
                return ProtocolRecord.model_validate(raw)
        raise AppError("Локальный протокол не найден.", status_code=404, code="PROTOCOL_NOT_FOUND")

    def create_protocol(self, req: ProtocolCreateRequest) -> ProtocolRecord:
        now_str = format_almaty_datetime(now_almaty())
        record = ProtocolRecord(
            id=f"proto-{uuid.uuid4().hex[:10]}",
            branch_id=req.branch_id,
            appointment_id=req.appointment_id,
            smart_visit_id=req.smart_visit_id,
            patient_id=req.patient_id,
            patient_name=req.patient_name.strip(),
            doctor_id=req.doctor_id,
            doctor_name=req.doctor_name.strip(),
            visit_date=req.visit_date.strip(),
            template_type=req.template_type.strip() or "Консультативный приём",
            status=req.status,
            fields=req.fields,
            synced_to_mydoc=False,
            disclaimer=LOCAL_PROTOCOL_DISCLAIMER,
            created_at=now_str,
            updated_at=now_str,
        )
        items = self._store.read_all()
        items.append(record.model_dump())
        self._store.write_all(items)
        return record

    def update_protocol(self, protocol_id: str, req: ProtocolUpdateRequest) -> ProtocolRecord:
        items = self._store.read_all()
        for idx, raw in enumerate(items):
            if raw.get("id") == protocol_id:
                record = ProtocolRecord.model_validate(raw)
                if req.template_type is not None:
                    record.template_type = req.template_type.strip()
                if req.status is not None:
                    record.status = req.status
                if req.fields is not None:
                    record.fields = req.fields
                record.synced_to_mydoc = False
                record.disclaimer = LOCAL_PROTOCOL_DISCLAIMER
                record.updated_at = format_almaty_datetime(now_almaty())
                items[idx] = record.model_dump()
                self._store.write_all(items)
                return record
        raise AppError("Локальный протокол не найден.", status_code=404, code="PROTOCOL_NOT_FOUND")


_protocol_service: Optional[ProtocolService] = None


def get_protocol_service() -> ProtocolService:
    global _protocol_service
    if _protocol_service is None:
        _protocol_service = ProtocolService()
    return _protocol_service
