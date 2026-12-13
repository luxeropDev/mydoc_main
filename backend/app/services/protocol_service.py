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
from app.services.sqlite_store import LocalSQLiteStore
from app.utils.time_utils import format_almaty_datetime, now_almaty


class ProtocolService:
    def __init__(self, storage_path: Optional[Path] = None) -> None:
        settings = get_settings()
        if storage_path is None:
            base_dir = Path(settings.local_storage_dir)
            db_path = base_dir / "mydoc_local.db"
            legacy_json = base_dir / "local_protocols.json"
        elif storage_path.suffix == ".db":
            db_path = storage_path
            legacy_json = storage_path.parent / "local_protocols.json"
        else:
            # Backward-compatible path handling when tests pass *.json
            legacy_json = storage_path
            db_path = storage_path.with_suffix(".db")

        self._store = LocalSQLiteStore(db_path)
        self._store.migrate_json_records(legacy_json, "protocol", ProtocolRecord.model_validate)

    def list_protocols(
        self,
        *,
        branch_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
    ) -> list[ProtocolRecord]:
        rows = self._store.list_protocols(
            branch_id=branch_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
        )
        return [ProtocolRecord.model_validate(r) for r in rows]

    def get_protocol(self, protocol_id: str) -> ProtocolRecord:
        raw = self._store.get_protocol(protocol_id)
        if raw is None:
            raise AppError("Локальный протокол не найден.", status_code=404, code="PROTOCOL_NOT_FOUND")
        return ProtocolRecord.model_validate(raw)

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
        self._store.insert_protocol(record.model_dump())
        return record

    def update_protocol(self, protocol_id: str, req: ProtocolUpdateRequest) -> ProtocolRecord:
        record = self.get_protocol(protocol_id)
        if req.template_type is not None:
            record.template_type = req.template_type.strip()
        if req.status is not None:
            record.status = req.status
        if req.fields is not None:
            record.fields = req.fields
        record.synced_to_mydoc = False
        record.disclaimer = LOCAL_PROTOCOL_DISCLAIMER
        record.updated_at = format_almaty_datetime(now_almaty())
        updated = self._store.update_protocol(
            protocol_id=protocol_id,
            template_type=record.template_type,
            status=record.status,
            fields=record.fields.model_dump(),
            disclaimer=record.disclaimer,
            updated_at=record.updated_at,
        )
        if not updated:
            raise AppError("Локальный протокол не найден.", status_code=404, code="PROTOCOL_NOT_FOUND")
        return record

    def delete_protocol(self, protocol_id: str) -> None:
        if not self._store.delete_protocol(protocol_id):
            raise AppError("Локальный протокол не найден.", status_code=404, code="PROTOCOL_NOT_FOUND")


_protocol_service: Optional[ProtocolService] = None


def get_protocol_service() -> ProtocolService:
    global _protocol_service
    if _protocol_service is None:
        _protocol_service = ProtocolService()
    return _protocol_service
