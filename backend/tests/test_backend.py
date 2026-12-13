import asyncio
import time
from pathlib import Path
import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import (
    MyDocAuthError,
    MyDocBusinessError,
    MyDocForbiddenError,
    MyDocNotFoundError,
    MyDocRateLimitError,
    MyDocUpstreamError,
)
from app.integrations.mydoc_client import MyDocClient
from app.integrations.rate_limiter import SerializedRateLimiter
from app.integrations.response_parser import parse_mydoc_response
from app.main import create_app
from app.schemas.booking import CreateAppointmentRequest
from app.schemas.protocol import LOCAL_PROTOCOL_DISCLAIMER, ProtocolCreateRequest, ProtocolFields
from app.schemas.smart_visit import SmartVisitAnswers, SmartVisitCreateRequest
from app.services.protocol_service import ProtocolService
from app.services.smart_visit_service import SmartVisitService, build_structured_brief


# --- 1. Response Parser & Error Mapping ---

def test_parse_mydoc_success():
    env = parse_mydoc_response(
        200,
        {"IsSuccess": True, "Error": None, "Data": [{"id": 1}], "Pagination": {"TotalCount": 1}},
    )
    assert env.is_success is True
    assert env.data == [{"id": 1}]
    assert env.pagination == {"TotalCount": 1}


def test_parse_mydoc_http_200_with_is_success_false_slot_taken():
    with pytest.raises(MyDocBusinessError) as exc:
        parse_mydoc_response(
            200,
            {"IsSuccess": False, "Error": "Выбранное время уже занято. Выберите другое.", "Data": None},
        )
    assert exc.value.code == "SLOT_ALREADY_TAKEN"
    assert exc.value.status_code == 409


def test_parse_mydoc_http_200_no_online_access():
    with pytest.raises(MyDocBusinessError) as exc:
        parse_mydoc_response(
            200,
            {"IsSuccess": False, "Error": "У пациента нет доступа к онлайн-записи. Обратитесь к администратору."},
        )
    assert exc.value.code == "NO_ONLINE_ACCESS"
    assert exc.value.status_code == 403


def test_parse_mydoc_http_errors():
    with pytest.raises(MyDocAuthError):
        parse_mydoc_response(401, {"IsSuccess": False, "Error": "Unauthorized"})
    with pytest.raises(MyDocForbiddenError):
        parse_mydoc_response(403, {"IsSuccess": False, "Error": "Forbidden"})
    with pytest.raises(MyDocNotFoundError):
        parse_mydoc_response(404, {"IsSuccess": False, "Error": "Not found"})
    with pytest.raises(MyDocRateLimitError):
        parse_mydoc_response(429, {"IsSuccess": False, "Error": "Too many requests"})
    with pytest.raises(MyDocUpstreamError):
        parse_mydoc_response(500, {"IsSuccess": False, "Error": "DB Error"})


# --- 2. Rate Limiter ---

@pytest.mark.asyncio
async def test_serialized_rate_limiter_enforces_interval():
    limiter = SerializedRateLimiter(min_interval_sec=0.06)
    t0 = time.monotonic()
    await asyncio.gather(limiter.acquire(), limiter.acquire(), limiter.acquire())
    elapsed = time.monotonic() - t0
    assert elapsed >= 0.10


# --- 3. MyDocClient Authorization Header (NO Bearer prefix) & Caching ---

@pytest.mark.asyncio
async def test_mydoc_client_sends_raw_token_without_bearer():
    seen_headers: list[str] = []
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        seen_headers.append(request.headers.get("Authorization", ""))
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 2, "name": "MD"}], "Pagination": None})

    settings = Settings(mydoc_api_token="raw-test-token-123", mydoc_rate_limit_interval_sec=0.0)
    client = MyDocClient(settings=settings, transport=httpx.MockTransport(handler))
    try:
        res1 = await client.get("branches", use_cache=True)
        res2 = await client.get("branches", use_cache=True)
        assert res1.data == [{"id": 2, "name": "MD"}]
        assert res2.data == [{"id": 2, "name": "MD"}]
        assert call_count == 1  # Second call served from TTL cache
        assert seen_headers == ["raw-test-token-123"]
        assert not seen_headers[0].startswith("Bearer ")
    finally:
        await client.close()


# --- 4. Appointment Validation ---

def test_appointment_validation_scenario_a_existing_patient():
    req = CreateAppointmentRequest(
        branch_id=2,
        master_id=15,
        service_ids="101, 102",
        day="2026-12-15",
        time_from="10:30",
        country_id=1,
        source=5,
        cl_id=999,
    )
    payload = req.to_mydoc_payload()
    assert payload["service_ids"] == "101,102"
    assert payload["cl_id"] == 999
    assert "cl_name" not in payload


def test_appointment_validation_scenario_b_new_patient():
    req = CreateAppointmentRequest(
        branch_id=2,
        master_id=15,
        service_ids="101",
        day="2026-12-15",
        time_from="14:00",
        country_id=1,
        source=5,
        cl_name="Тестовый Пациент",
        cl_dob="15.05.1992",
        cl_sex="1",
        cl_phone="+7 (777) 123-45-67",
        cl_resident=1,
        cl_iin="920515300123",
    )
    payload = req.to_mydoc_payload()
    assert payload["cl_phone"] == "77771234567"
    assert payload["cl_iin"] == "920515300123"


def test_appointment_validation_rejects_bad_iin():
    with pytest.raises(ValueError):
        CreateAppointmentRequest(
            branch_id=2,
            master_id=15,
            service_ids="101",
            day="2026-12-15",
            time_from="14:00",
            country_id=1,
            source=5,
            cl_name="Тест",
            cl_dob="15.05.1992",
            cl_sex="1",
            cl_phone="77771234567",
            cl_resident=1,
            cl_iin="12345",
        )


# --- 5. Smart Visit Brief Builder & Storage ---

def test_smart_visit_brief_preserves_patient_words_and_flags_missing(tmp_path: Path):
    answers = SmartVisitAnswers(
        visit_reason="Плановый осмотр терапевта",
        symptoms_own_words="Периодическая усталость по вечерам",
        duration="Около 2 недель",
        triggers_and_relief="",
        current_medications="",
        important_notes="Аллергия на пенициллин",
        questions_for_doctor="Какие базовые анализы стоит сдать?",
    )
    brief = build_structured_brief(answers)
    assert "Плановый осмотр терапевта" in brief.reason_for_visit
    assert "Периодическая усталость по вечерам" in brief.patient_complaints
    assert "Аллергия на пенициллин" in brief.additional_context
    assert len(brief.items_to_clarify) >= 2

    svc = SmartVisitService(storage_path=tmp_path / "sv.json")
    created = svc.create_record(
        SmartVisitCreateRequest(branch_id=2, patient_name="Айгерим", answers=answers)
    )
    assert created.synced_to_mydoc is False
    assert len(svc.list_records(branch_id=2)) == 1


# --- 6. Local Protocol Service ---

def test_local_protocol_enforces_disclaimer(tmp_path: Path):
    svc = ProtocolService(storage_path=tmp_path / "protocols.json")
    proto = svc.create_protocol(
        ProtocolCreateRequest(
            branch_id=2,
            patient_name="Айгерим",
            doctor_name="Д-р Сериков",
            visit_date="2026-12-15",
            fields=ProtocolFields(complaints="Усталость", recommendations="Контроль режима сна"),
        )
    )
    assert proto.synced_to_mydoc is False
    assert proto.disclaimer == LOCAL_PROTOCOL_DISCLAIMER


# --- 7. FastAPI App Smoke Tests ---

def test_fastapi_health_and_demo_login():
    app = create_app()
    client = TestClient(app)

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_login = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77777888888", "quick_demo": True},
    )
    assert r_login.status_code == 200
    body = r_login.json()
    assert body["demo_mode"] is True
    assert body["role"] == "patient"
    assert body["session_token"].startswith("mdc1.")


# --- 8. Security, RBAC, Session Expiration, Branch Access, Privacy ---

def test_protected_routes_require_auth():
    app = create_app()
    client = TestClient(app)
    assert client.get("/api/v1/branches").status_code == 401
    assert client.get("/api/v1/protocols").status_code == 401
    assert client.get("/api/v1/smart-visit").status_code == 401
    assert client.get("/api/v1/doctor/schedule?branch_id=2").status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401


def test_rbac_blocks_patient_from_doctor_routes_and_protocol_writes():
    from app.core.security import SessionContext, issue_session_token

    app = create_app()
    client = TestClient(app)

    patient_token = issue_session_token(
        SessionContext(
            role="patient",
            display_name="Айгерим",
            phone_masked="+7 (777) ***-**-88",
            patient_id=101,
            allowed_branch_ids=[2],
            exp=int(time.time()) + 3600,
        )
    )
    headers = {"Authorization": f"Bearer {patient_token}"}

    # Patient cannot access doctor endpoints
    assert client.get("/api/v1/doctor/schedule?branch_id=2", headers=headers).status_code == 403
    assert client.get("/api/v1/doctor/staff?branch_id=2", headers=headers).status_code == 403
    assert client.get("/api/v1/patients?branch_id=2", headers=headers).status_code == 403

    # Patient cannot create a medical protocol
    r_proto = client.post(
        "/api/v1/protocols",
        headers=headers,
        json={
            "branch_id": 2,
            "patient_name": "Айгерим",
            "doctor_name": "Врач",
            "visit_date": "2026-12-15",
            "fields": {},
        },
    )
    assert r_proto.status_code == 403

    # Patient cannot access unauthorized branch
    assert client.get("/api/v1/protocols?branch_id=999", headers=headers).status_code == 403

    # Patient cannot access another patient's data
    assert client.get("/api/v1/protocols?branch_id=2&patient_id=999", headers=headers).status_code == 403


def test_expired_and_revoked_sessions_rejected():
    from app.core.security import SessionContext, issue_session_token

    app = create_app()
    client = TestClient(app)

    expired_token = issue_session_token(
        SessionContext(
            role="doctor",
            display_name="Врач",
            phone_masked="+7 (701) ***-**-34",
            allowed_branch_ids=[2],
            exp=int(time.time()) - 10,
        )
    )
    r_exp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert r_exp.status_code == 401
    assert r_exp.json()["code"] == "SESSION_EXPIRED"

    valid_token = issue_session_token(
        SessionContext(
            role="doctor",
            display_name="Врач",
            phone_masked="+7 (701) ***-**-34",
            allowed_branch_ids=[2],
            exp=int(time.time()) + 3600,
        )
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {valid_token}"}).status_code == 200
    assert client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {valid_token}"}).status_code == 200
    r_rev = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {valid_token}"})
    assert r_rev.status_code == 401
    assert r_rev.json()["code"] == "SESSION_REVOKED"


def test_privacy_masking_and_rate_limit_default():
    from app.api.v1.mydoc import _sanitize_patient
    from app.integrations.mydoc_client import _sanitize_log_params

    s = Settings(_env_file=None)
    assert s.mydoc_rate_limit_interval_sec == 2.0

    sanitized = _sanitize_patient(
        {"id": 1, "branch_id": 2, "fio": "Иванов И.", "phone": "77771234567", "iin": "920515300123"}
    )
    assert "77771234567" not in (sanitized["phone"] or "")
    assert "920515300123" not in (sanitized["iin_masked"] or "")
    assert sanitized["phone_masked"] == "+7 (777) ***-**-67"

    logged = _sanitize_log_params({"branch_id": 2, "iin": "920515300123", "phone": "77771234567"})
    assert logged["branch_id"] == 2
    assert logged["iin"] == "***"
    assert logged["phone"] == "***"
