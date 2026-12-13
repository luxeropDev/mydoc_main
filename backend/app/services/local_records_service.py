"""Local implementations of sections that MyDoc REST API v1.1 does not expose.

Organizer answer: "Если нужных методов нет в API — можно реализовать локально. Будет засчитано."
Everything here lives in the local SQLite store, is scoped by (patient_id, branch_id) and is
explicitly marked: ``source_system='local'`` and ``demo=True`` for synthetic seed data.
Nothing here is ever presented as data received from, or sent to, MyDoc.
"""
from __future__ import annotations

import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any, Optional

from app.core.config import get_settings
from app.services.sqlite_store import LocalSQLiteStore
from app.utils.time_utils import format_almaty_date, format_almaty_datetime, now_almaty

DEMO_NOTICE = "DEMO — синтетические данные. Метода в MyDoc API v1.1 нет; раздел реализован локально."
RECORD_KINDS = ("lab_result", "document", "media", "payment", "bonus")
MEDIA_DIR = Path(__file__).resolve().parent.parent / "static" / "demo_media"


def _days_ago(n: int) -> str:
    return format_almaty_date(now_almaty() - timedelta(days=n))


def _seed_rows(patient_id: int, branch_id: int) -> list[dict[str, Any]]:
    """Deterministic synthetic seed set. Varies by branch so that branch isolation is visible."""
    variant = branch_id % 2  # two different clinics -> two different data sets
    p = f"{branch_id}-{patient_id}"
    rows: list[dict[str, Any]] = []

    if variant == 0:
        rows += [
            {
                "kind": "lab_result", "n": 1, "title": "Общий анализ крови", "category": "Гематология",
                "status": "ready", "days": 6,
                "payload": {"analytes": [
                    {"name": "Гемоглобин", "value": "138", "unit": "г/л", "ref": "120–160", "flag": "normal"},
                    {"name": "Лейкоциты", "value": "6.1", "unit": "×10⁹/л", "ref": "4.0–9.0", "flag": "normal"},
                    {"name": "Тромбоциты", "value": "245", "unit": "×10⁹/л", "ref": "180–320", "flag": "normal"},
                    {"name": "СОЭ", "value": "17", "unit": "мм/ч", "ref": "2–15", "flag": "high"},
                ]},
            },
            {
                "kind": "lab_result", "n": 2, "title": "Биохимия: глюкоза, холестерин", "category": "Биохимия",
                "status": "ready", "days": 20,
                "payload": {"analytes": [
                    {"name": "Глюкоза", "value": "5.2", "unit": "ммоль/л", "ref": "3.9–6.1", "flag": "normal"},
                    {"name": "Холестерин общий", "value": "5.4", "unit": "ммоль/л", "ref": "< 5.2", "flag": "high"},
                ]},
            },
            {
                "kind": "lab_result", "n": 3, "title": "Общий анализ мочи", "category": "Клиника",
                "status": "in_progress", "days": 0, "payload": {"analytes": []},
            },
            {
                "kind": "document", "n": 1, "title": "Направление на лабораторные исследования", "category": "Направления",
                "status": "available", "days": 7,
                "payload": {"body": "Направление (DEMO).\nИсследования: общий анализ крови, общий анализ мочи.\nДокумент синтетический и сформирован локально для демонстрации."},
            },
            {
                "kind": "document", "n": 2, "title": "Договор на оказание платных медицинских услуг", "category": "Договоры",
                "status": "available", "days": 30,
                "payload": {"body": "Договор (DEMO).\nТиповой текст договора на оказание платных медицинских услуг.\nДокумент синтетический."},
            },
            {
                "kind": "media", "n": 1, "title": "УЗИ органов брюшной полости — снимок 1", "category": "УЗИ",
                "status": "available", "days": 6, "payload": {"media_type": "image", "file": "us_demo_1.png"},
            },
            {
                "kind": "media", "n": 2, "title": "УЗИ органов брюшной полости — снимок 2", "category": "УЗИ",
                "status": "available", "days": 6, "payload": {"media_type": "image", "file": "us_demo_2.png"},
            },
            {"kind": "payment", "n": 1, "title": "Консультация врача терапевта", "category": "Kaspi (DEMO)",
             "status": "demo", "days": 6, "amount": 8000.0, "payload": {"method": "Kaspi QR"}},
            {"kind": "payment", "n": 2, "title": "Общий анализ крови", "category": "WebKassa (DEMO)",
             "status": "demo", "days": 6, "amount": 3500.0, "payload": {"method": "Касса клиники"}},
            {"kind": "bonus", "n": 1, "title": "Начисление за визит", "category": "accrual",
             "status": "demo", "days": 6, "amount": 400.0, "payload": {}},
            {"kind": "bonus", "n": 2, "title": "Списание при оплате анализов", "category": "redemption",
             "status": "demo", "days": 5, "amount": -150.0, "payload": {}},
            {"kind": "bonus", "n": 3, "title": "Приветственные бонусы", "category": "accrual",
             "status": "demo", "days": 40, "amount": 1000.0, "payload": {}},
        ]
    else:
        rows += [
            {
                "kind": "lab_result", "n": 1, "title": "Ферритин", "category": "Биохимия",
                "status": "ready", "days": 3,
                "payload": {"analytes": [
                    {"name": "Ферритин", "value": "42", "unit": "нг/мл", "ref": "20–250", "flag": "normal"},
                ]},
            },
            {
                "kind": "document", "n": 1, "title": "Справка о посещении", "category": "Справки",
                "status": "available", "days": 3,
                "payload": {"body": "Справка о посещении (DEMO).\nДокумент синтетический и сформирован локально для демонстрации."},
            },
            {
                "kind": "media", "n": 1, "title": "УЗИ почек — снимок", "category": "УЗИ",
                "status": "available", "days": 3, "payload": {"media_type": "image", "file": "us_demo_2.png"},
            },
            {"kind": "payment", "n": 1, "title": "УЗИ почек", "category": "Kaspi (DEMO)",
             "status": "demo", "days": 3, "amount": 6500.0, "payload": {"method": "Kaspi QR"}},
            {"kind": "bonus", "n": 1, "title": "Начисление за визит", "category": "accrual",
             "status": "demo", "days": 3, "amount": 250.0, "payload": {}},
        ]

    now_str = format_almaty_datetime(now_almaty())
    out = []
    for r in rows:
        out.append(
            {
                "id": f"demo-{r['kind']}-{p}-{r['n']}",
                "kind": r["kind"],
                "branch_id": branch_id,
                "patient_id": patient_id,
                "title": r["title"],
                "category": r["category"],
                "status": r["status"],
                "record_date": _days_ago(r["days"]),
                "amount": r.get("amount"),
                "payload": r["payload"],
                "origin": "demo_seed",
                "created_at": now_str,
            }
        )
    return out


class LocalRecordsService:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        settings = get_settings()
        path = db_path or (Path(settings.local_storage_dir) / "mydoc_local.db")
        self._store = LocalSQLiteStore(path)
        self._seeded: set[tuple[int, int]] = set()

    @property
    def store(self) -> LocalSQLiteStore:
        return self._store

    def ensure_seed(self, patient_id: int, branch_id: int) -> None:
        settings = get_settings()
        # Synthetic DEMO data is attached ONLY to the organizer-provided test patient: real patient
        # cards opened by a doctor never get invented results (they see an honest empty state).
        # In MYDOC_MODE=synthetic the only seeded card is the fictional demo patient.
        if settings.is_synthetic_mydoc:
            from app.integrations.synthetic_mydoc import SYNTHETIC_PATIENT_ID

            seed_patient_id: Optional[int] = SYNTHETIC_PATIENT_ID
        else:
            seed_patient_id = settings.demo_patient_id
        if not settings.demo_records_enabled or seed_patient_id is None:
            return
        if int(patient_id) != int(seed_patient_id):
            return
        key = (int(patient_id), int(branch_id))
        if key in self._seeded:
            return
        for row in _seed_rows(*key):
            self._store.insert_record(row, ignore_existing=True)
        self._seeded.add(key)

    def list_records(self, kind: str, *, patient_id: int, branch_id: int) -> list[dict[str, Any]]:
        self.ensure_seed(patient_id, branch_id)
        return [self._present(r) for r in self._store.list_records(kind=kind, patient_id=patient_id, branch_id=branch_id)]

    def get_record(self, record_id: str) -> Optional[dict[str, Any]]:
        raw = self._store.get_record(record_id)
        return self._present(raw) if raw else None

    @staticmethod
    def _present(r: dict[str, Any]) -> dict[str, Any]:
        out = {k: v for k, v in r.items() if k != "origin"}
        out["demo"] = r["origin"] == "demo_seed"
        out["source_system"] = "local"
        if r["kind"] == "media":
            payload = dict(r.get("payload") or {})
            payload.pop("file", None)  # server-side file name is never exposed
            payload["file_url"] = f"/api/v1/records/media/{r['id']}/file"
            out["payload"] = payload
        return out

    def media_file_path(self, record: dict[str, Any]) -> Optional[Path]:
        raw = self._store.get_record(record["id"])
        name = (raw or {}).get("payload", {}).get("file")
        if not name or "/" in name or "\\" in name or name.startswith("."):
            return None
        path = (MEDIA_DIR / name).resolve()
        if path.parent != MEDIA_DIR.resolve() or not path.is_file():
            return None
        return path

    # --- notifications --------------------------------------------------------------------
    def notify(
        self,
        *,
        recipient_role: str,
        recipient_id: Any,
        branch_id: int,
        kind: str,
        title: str,
        body: str,
        related_id: Optional[str] = None,
    ) -> None:
        if recipient_id is None:
            return
        self._store.insert_notification(
            {
                "id": f"ntf-{uuid.uuid4().hex[:12]}",
                "recipient_role": recipient_role,
                "recipient_id": str(recipient_id),
                "branch_id": branch_id,
                "kind": kind,
                "title": title,
                "body": body,
                # Green API sending is not wired in this build: never claim WhatsApp delivery.
                "channel_whatsapp": "not_configured",
                "related_id": related_id,
                "created_at": format_almaty_datetime(now_almaty()),
            }
        )


_service: Optional[LocalRecordsService] = None


def get_local_records_service() -> LocalRecordsService:
    global _service
    if _service is None:
        _service = LocalRecordsService()
    return _service


def reset_local_records_service() -> None:
    global _service
    _service = None
