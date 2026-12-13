import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.main import create_app
from app.schemas.protocol import LOCAL_PROTOCOL_DISCLAIMER, ProtocolCreateRequest, ProtocolFields, ProtocolUpdateRequest
from app.schemas.smart_visit import SmartVisitAnswers, SmartVisitCreateRequest, SmartVisitUpdateRequest
from app.services.protocol_service import ProtocolService
from app.services.smart_visit_service import SmartVisitService


# --- SQLite CRUD, Restart Persistence, Concurrency, Migration & Isolation ---

def test_sqlite_protocol_crud_and_restart_persistence(tmp_path: Path):
    db_path = tmp_path / "mydoc_local.db"
    svc = ProtocolService(storage_path=db_path)

    created = svc.create_protocol(
        ProtocolCreateRequest(
            branch_id=2,
            patient_id=101,
            patient_name="Айгерим",
            doctor_id=5,
            doctor_name="Д-р Сериков",
            visit_date="2026-12-15",
            fields=ProtocolFields(complaints="Головная боль"),
        )
    )
    assert created.synced_to_mydoc is False
    assert created.disclaimer == LOCAL_PROTOCOL_DISCLAIMER

    # Update
    updated = svc.update_protocol(
        created.id,
        ProtocolUpdateRequest(
            status="completed",
            fields=ProtocolFields(complaints="Головная боль", recommendations="Отдых"),
        ),
    )
    # Legacy "completed" input is normalized to the explicit local status.
    assert updated.status == "completed_local"
    assert updated.sync_status == "not_synced"
    assert updated.fields.recommendations == "Отдых"
    assert updated.synced_to_mydoc is False

    # Simulate restart with new service instance pointing at same DB
    svc_restarted = ProtocolService(storage_path=db_path)
    fetched = svc_restarted.get_protocol(created.id)
    assert fetched.status == "completed_local"
    assert fetched.sync_status == "not_synced"
    assert fetched.fields.recommendations == "Отдых"

    # Delete
    svc_restarted.delete_protocol(created.id)
    assert svc_restarted.list_protocols(branch_id=2) == []


def test_sqlite_smart_visit_crud_and_isolation(tmp_path: Path):
    db_path = tmp_path / "mydoc_local.db"
    svc = SmartVisitService(storage_path=db_path)

    r1 = svc.create_record(
        SmartVisitCreateRequest(
            branch_id=2,
            patient_id=101,
            patient_name="Пациент 101",
            answers=SmartVisitAnswers(visit_reason="Осмотр"),
        )
    )
    r2 = svc.create_record(
        SmartVisitCreateRequest(
            branch_id=2,
            patient_id=202,
            patient_name="Пациент 202",
            answers=SmartVisitAnswers(visit_reason="Повторный приём"),
        )
    )
    assert r1.synced_to_mydoc is False
    assert [x.id for x in svc.list_records(patient_id=101)] == [r1.id]
    assert [x.id for x in svc.list_records(patient_id=202)] == [r2.id]

    updated = svc.update_record(r1.id, SmartVisitUpdateRequest(status="confirmed", doctor_notes="Проверено"))
    assert updated.status == "confirmed"
    assert updated.doctor_notes == "Проверено"

    svc.delete_record(r2.id)
    assert svc.list_records(patient_id=202) == []


def test_sqlite_concurrent_writes_no_data_loss(tmp_path: Path):
    db_path = tmp_path / "concurrent.db"
    svc = ProtocolService(storage_path=db_path)

    def create_one(idx: int) -> str:
        rec = svc.create_protocol(
            ProtocolCreateRequest(
                branch_id=2,
                patient_id=idx,
                patient_name=f"Пациент {idx}",
                doctor_name="Врач",
                visit_date="2026-12-15",
                fields=ProtocolFields(complaints=f"Жалоба {idx}"),
            )
        )
        return rec.id

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(create_one, range(20)))

    assert len(set(ids)) == 20
    all_records = svc.list_protocols(branch_id=2)
    assert len(all_records) == 20


def test_sqlite_idempotent_json_migration_and_corrupted_record_handling(tmp_path: Path):
    legacy_sv = tmp_path / "smart_visits.json"
    valid_record = {
        "id": "sv-legacy001",
        "branch_id": 2,
        "appointment_id": 55,
        "patient_id": 101,
        "patient_name": "Мигрированный Пациент",
        "doctor_id": 5,
        "doctor_name": "Врач",
        "visit_date": "2026-12-14",
        "status": "submitted",
        "raw_answers": {
            "visit_reason": "Плановый визит",
            "symptoms_own_words": "Усталость",
            "duration": "3 дня",
            "triggers_and_relief": "",
            "current_medications": "",
            "important_notes": "",
            "questions_for_doctor": "",
        },
        "brief": {
            "reason_for_visit": "Плановый визит",
            "patient_complaints": "Усталость",
            "duration_summary": "3 дня",
            "additional_context": "Дополнительные обстоятельства не указаны",
            "reported_medications": "Пациент не указал принимаемые препараты",
            "questions_to_discuss": "Вопросы к врачу не сформулированы заранее",
            "items_to_clarify": [],
        },
        "doctor_notes": "",
        "synced_to_mydoc": False,
        "created_at": "2026-12-14 10:00:00",
        "updated_at": "2026-12-14 10:00:00",
    }
    corrupted_record = {"id": "sv-broken", "branch_id": "not-an-int"}
    legacy_sv.write_text(json.dumps([valid_record, corrupted_record], ensure_ascii=False), encoding="utf-8")

    # First startup migrates valid record, skips corrupted, preserves legacy JSON file
    db_path = tmp_path / "mydoc_local.db"
    svc1 = SmartVisitService(storage_path=db_path)
    items1 = svc1.list_records(branch_id=2)
    assert len(items1) == 1
    assert items1[0].id == "sv-legacy001"
    assert items1[0].synced_to_mydoc is False
    assert legacy_sv.exists()  # Original JSON NOT deleted

    # Second startup is idempotent (no duplicate records)
    svc2 = SmartVisitService(storage_path=db_path)
    items2 = svc2.list_records(branch_id=2)
    assert len(items2) == 1


# --- Single-flight Deduplication & Doctor Schedule Optimization ---

@pytest.mark.asyncio
async def test_mydoc_client_single_flight_deduplicates_concurrent_gets():
    call_count = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 2}], "Pagination": None})

    settings = Settings(mydoc_api_token="raw-test-token", mydoc_rate_limit_interval_sec=0.02)
    client = MyDocClient(settings=settings, transport=httpx.MockTransport(handler))
    try:
        r1, r2, r3 = await asyncio.gather(
            client.get("branches", use_cache=True),
            client.get("branches", use_cache=True),
            client.get("branches", use_cache=True),
        )
        assert call_count == 1
        assert r1.data == r2.data == r3.data == [{"id": 2}]
    finally:
        await client.close()


def test_doctor_schedule_optimization_skips_unused_calls_and_reuses_cache():
    upstream_calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.rstrip("/").split("/")[-1]
        upstream_calls.append(path)
        if path == "journal":
            # Return empty when day=2026-12-01, non-empty when day=2026-12-15
            if request.url.params.get("day") == "2026-12-01":
                return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [{"id": 10, "patient_id": 101, "branch_id": 2, "master_id": 5, "day": 1797292800, "timefrom": 1797328800, "timeto": 1797330600, "status": 1, "rec_status": 1, "details": [{"detail_id": 1, "service_id": 10, "cost": 5000, "detail_status": 1}]}],
                    "Pagination": None,
                },
            )
        if path == "services":
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 10, "name": "Приём терапевта"}], "Pagination": None})
        if path == "users":
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 5, "fullname": "Д-р Сериков"}], "Pagination": None})
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    settings = Settings(mydoc_api_token="raw-test-token", mydoc_rate_limit_interval_sec=0.05)
    mock_client = MyDocClient(settings=settings, transport=httpx.MockTransport(handler))
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client

    doc_token = issue_session_token(
        SessionContext(
            role="doctor",
            display_name="Врач",
            phone_masked="+7 (701) ***-**-34",
            allowed_branch_ids=[2],
            exp=int(time.time()) + 3600,
        )
    )
    headers = {"Authorization": f"Bearer {doc_token}"}
    tc = TestClient(app)

    # 1. Empty schedule skips services + users (only 2 calls instead of 4!)
    upstream_calls.clear()
    r_empty = tc.get("/api/v1/doctor/schedule?branch_id=2&day=2026-12-01", headers=headers)
    assert r_empty.status_code == 200
    assert upstream_calls == ["journal", "worktime"]

    # 2. Another day: worktime is day-scoped (MyDoc /worktime ``day`` filter), so it is fetched for
    #    that day; services + users are loaded once because the schedule is non-empty.
    upstream_calls.clear()
    r_first = tc.get("/api/v1/doctor/schedule?branch_id=2&day=2026-12-15", headers=headers)
    assert r_first.status_code == 200
    assert r_first.json()["data"]["appointments"][0]["doctor_name"] == "Д-р Сериков"
    assert upstream_calls == ["journal", "worktime", "services", "users"]

    # 3. Subsequent schedule fetch hits cache for worktime, services, users -> ONLY 1 upstream call (journal)!
    upstream_calls.clear()
    r_warm = tc.get("/api/v1/doctor/schedule?branch_id=2&day=2026-12-15", headers=headers)
    assert r_warm.status_code == 200
    assert upstream_calls == ["journal"]


def test_reschedule_appointment_checks_slot_conflict_and_succeeds():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.rstrip("/")
        if path.endswith("/journal"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [{"id": 10, "patient_id": 101, "branch_id": 2, "master_id": 5, "rec_status": 1, "details": []}],
                    "Pagination": None,
                },
            )
        if path.endswith("/bookingavailability"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": {
                        "date": "2026-12-20",
                        "slots": [{"from": 1, "to": 2, "from_time": "15:00", "to_time": "15:30"}],
                        "available_dates": ["2026-12-20"],
                    },
                    "Pagination": None,
                },
            )
        if request.method == "PATCH" and path.endswith("/appointments/10"):
            body = json.loads(request.content.decode("utf-8"))
            # Ensure branch_id is NOT forwarded to MyDoc PATCH payload
            assert "branch_id" not in body
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": {"id": 10, "day": body["day"], "time_from": body["time_from"], "time_to": "15:30", "master_id": 5},
                    "Pagination": None,
                },
            )
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    settings = Settings(mydoc_api_token="raw-test-token", mydoc_rate_limit_interval_sec=0.0)
    mock_client = MyDocClient(settings=settings, transport=httpx.MockTransport(handler))
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client

    pat_token = issue_session_token(
        SessionContext(
            role="patient",
            display_name="Пациент",
            phone_masked="+7 (777) ***-**-88",
            patient_id=101,
            allowed_branch_ids=[2],
            exp=int(time.time()) + 3600,
        )
    )
    headers = {"Authorization": f"Bearer {pat_token}"}
    tc = TestClient(app)

    # Conflict slot (11:00 is not in available slots) -> 409 SLOT_ALREADY_TAKEN
    r_conflict = tc.patch(
        "/api/v1/appointments/10",
        headers=headers,
        json={"day": "2026-12-20", "time_from": "11:00", "master_id": 5, "service_ids": "10", "branch_id": 2},
    )
    assert r_conflict.status_code == 409
    assert r_conflict.json()["code"] == "SLOT_ALREADY_TAKEN"

    # Available slot (15:00) -> 200 OK
    r_ok = tc.patch(
        "/api/v1/appointments/10",
        headers=headers,
        json={"day": "2026-12-20", "time_from": "15:00", "master_id": 5, "service_ids": "10", "branch_id": 2},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["data"]["time_from"] == "15:00"
