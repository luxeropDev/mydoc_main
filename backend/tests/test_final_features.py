"""Final implementation: AI Protocol Assistant, local sections, notifications, booking idempotency,
doctor-side appointment IDOR, protocol lifecycle, SQLite migration, patient binding.
All upstream calls use mock transports / mock providers: no paid LLM calls, no live MyDoc writes."""
import json
import sqlite3
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.main import create_app
from app.schemas.protocol import ProtocolCreateRequest, ProtocolFields, ProtocolUpdateRequest
from app.services.ai.protocol_service import AIProtocolService, check_grounding, get_ai_protocol_service
from app.services.ai.providers import GeminiProvider, LLMProviderError, LLMTimeoutError
from app.services.protocol_service import ProtocolService

SYNTH_NOTES = (
    "Пациент обратился с жалобами на периодическую головную боль. Симптомы беспокоят несколько дней. "
    "Необходимо внести результаты осмотра и рекомендации."
)
EMPTY_DRAFT = {
    "complaints": "", "anamnesis": "", "objective_exam": "", "examination_results": "",
    "doctor_conclusion": "", "recommendations": "", "clarification_needed": [],
}


def _token(role="doctor", patient_id=None, branches=(2,), doctor_id=None, phone="+7 (701) ***-**-34"):
    return {"Authorization": issue_session_token(SessionContext(
        role=role, display_name="T", phone_masked=phone, patient_id=patient_id, doctor_id=doctor_id,
        allowed_branch_ids=list(branches), exp=int(time.time()) + 600))}


def _ok(data, pagination=None):
    return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": data, "Pagination": pagination})


def _client(handler=None, ai_service=None):
    app = create_app()
    if handler is not None:
        s = Settings(_env_file=None, mydoc_api_token="t", mydoc_rate_limit_interval_sec=0.0)
        app.dependency_overrides[get_mydoc_client] = lambda: MyDocClient(settings=s, transport=httpx.MockTransport(handler))
    if ai_service is not None:
        app.dependency_overrides[get_ai_protocol_service] = lambda: ai_service
    return TestClient(app, raise_server_exceptions=False)


class MockProvider:
    name = "mock"
    model = "mock-1"

    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.calls = result, exc, []

    async def generate_json(self, *, system_prompt, user_prompt, schema):
        self.calls.append(user_prompt)
        if self.exc:
            raise self.exc
        return self.result if isinstance(self.result, str) else json.dumps(self.result, ensure_ascii=False)


def _ai(provider, **overrides):
    s = Settings(_env_file=None, ai_enabled=True, ai_provider="ollama", **overrides)
    return AIProtocolService(settings=s, provider=provider)


def _structure(client, text=SYNTH_NOTES, headers=None, ptype="consultation"):
    return client.post("/api/v1/ai/protocol/structure", headers=headers or _token(),
                       json={"protocol_type": ptype, "source_text": text})


# ---------------------------------------------------------------- AI Protocol Assistant
def test_ai_disabled_returns_503_and_manual_fill_stays_possible():
    svc = AIProtocolService(settings=Settings(_env_file=None, ai_enabled=False), provider=MockProvider(EMPTY_DRAFT))
    r = _structure(_client(ai_service=svc))
    assert r.status_code == 503 and r.json()["code"] == "AI_DISABLED"
    assert "вручную" in r.json()["message"]


def test_ai_missing_api_key_for_cloud_provider():
    s = Settings(_env_file=None, ai_enabled=True, ai_provider="gemini", ai_api_key="")
    svc = AIProtocolService(settings=s)
    r = _structure(_client(ai_service=svc))
    assert r.status_code == 503 and r.json()["code"] == "AI_NOT_CONFIGURED"
    st = _client(ai_service=svc).get("/api/v1/ai/status", headers=_token()).json()
    assert st["configured"] is False and st["provider"] == "gemini"


def test_ai_valid_json_returns_draft_and_empty_fields_stay_empty():
    prov = MockProvider({**EMPTY_DRAFT, "complaints": "Периодическая головная боль",
                         "anamnesis": "Симптомы беспокоят несколько дней"})
    r = _structure(_client(ai_service=_ai(prov)))
    body = r.json()
    assert r.status_code == 200, body
    assert body["status"] == "draft" and body["ai_generated"] is True and body["success"] is True
    assert body["draft"]["complaints"] == "Периодическая головная боль"
    for f in ("objective_exam", "examination_results", "doctor_conclusion", "recommendations"):
        assert body["draft"][f] == ""
    assert body["removed_fields"] == []


def test_ai_invalid_json_and_unknown_keys_rejected():
    for bad in ("not json at all", json.dumps(["list"]), json.dumps({**EMPTY_DRAFT, "diagnosis": "x"}),
                json.dumps({**EMPTY_DRAFT, "complaints": 5})):
        r = _structure(_client(ai_service=_ai(MockProvider(bad))))
        assert r.status_code == 502 and r.json()["code"] == "AI_INVALID_RESPONSE", bad


def test_ai_oversized_output_rejected():
    big = json.dumps({**EMPTY_DRAFT, "complaints": "головная боль " * 5000}, ensure_ascii=False)
    r = _structure(_client(ai_service=_ai(MockProvider(big), ai_max_output_bytes=2000)))
    assert r.status_code == 502


def test_ai_timeout_and_provider_error():
    r = _structure(_client(ai_service=_ai(MockProvider(exc=LLMTimeoutError("t")))))
    assert r.status_code == 504 and r.json()["code"] == "AI_TIMEOUT"
    r = _structure(_client(ai_service=_ai(MockProvider(exc=LLMProviderError("boom")))))
    assert r.status_code == 502 and r.json()["code"] == "AI_PROVIDER_ERROR"


def test_gemini_http_error_and_timeout_do_not_leak_key():
    secret = "SECRET-KEY-should-never-leak"
    s = Settings(_env_file=None, ai_enabled=True, ai_provider="gemini", ai_api_key=secret)
    seen = {}

    def err(req):
        seen["url"], seen["hdr"] = str(req.url), req.headers.get("x-goog-api-key")
        return httpx.Response(500, text=f"upstream failure echo {secret}")
    svc = AIProtocolService(settings=s, provider=GeminiProvider(s, transport=httpx.MockTransport(err)))
    r = _structure(_client(ai_service=svc))
    assert r.status_code == 502 and secret not in r.text
    assert secret not in seen["url"] and seen["hdr"] == secret  # key travels in a header, not the URL

    def slow(req):
        raise httpx.ReadTimeout("slow", request=req)
    svc = AIProtocolService(settings=s, provider=GeminiProvider(s, transport=httpx.MockTransport(slow)))
    assert _structure(_client(ai_service=svc)).status_code == 504


def test_ai_input_too_long_and_pii_rejected_before_provider_call():
    prov = MockProvider(EMPTY_DRAFT)
    c = _client(ai_service=_ai(prov, ai_max_input_length=100))
    assert _structure(c, text="головная боль " * 20).status_code == 413
    c = _client(ai_service=_ai(prov))
    r = _structure(c, text="Пациент ИИН 920515300123 жалуется на головную боль")
    assert r.status_code == 422 and r.json()["code"] == "AI_PII_DETECTED"
    r = _structure(c, text="Головная боль, телефон +7 701 555 12 34 для связи")
    assert r.status_code == 422
    assert prov.calls == []


def test_patient_cannot_use_doctor_ai_endpoint():
    prov = MockProvider(EMPTY_DRAFT)
    c = _client(ai_service=_ai(prov))
    assert _structure(c, headers=_token(role="patient", patient_id=101)).status_code == 403
    assert c.get("/api/v1/ai/status", headers=_token(role="patient", patient_id=101)).status_code == 403
    assert c.post("/api/v1/ai/protocol/structure", json={"source_text": SYNTH_NOTES}).status_code == 401
    assert prov.calls == []


def test_ai_invented_diagnosis_prescription_and_numbers_are_removed():
    prov = MockProvider({
        **EMPTY_DRAFT,
        "complaints": "Периодическая головная боль",
        "doctor_conclusion": "Мигрень без ауры, код МКБ G43.0",
        "recommendations": "Ибупрофен 400 мг 3 раза в день",
        "objective_exam": "АД 120/80, пульс 72",
    })
    body = _structure(_client(ai_service=_ai(prov))).json()
    assert body["draft"]["complaints"] == "Периодическая головная боль"
    assert body["draft"]["doctor_conclusion"] == ""
    assert body["draft"]["recommendations"] == ""
    assert body["draft"]["objective_exam"] == ""
    assert set(body["removed_fields"]) == {"doctor_conclusion", "recommendations", "objective_exam"}
    assert any("не найден в заметках" in c for c in body["clarification_needed"])


def test_grounding_helper():
    assert check_grounding("Периодическая головная боль", SYNTH_NOTES)
    assert not check_grounding("Назначен парацетамол 500 мг", SYNTH_NOTES)
    assert check_grounding("", SYNTH_NOTES)


def test_ai_rate_limited_per_doctor():
    c = _client(ai_service=_ai(MockProvider(EMPTY_DRAFT), ai_rate_limit_per_minute=2))
    codes = [_structure(c).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_ai_draft_edit_save_and_reopen_after_restart(tmp_path):
    db = tmp_path / "p.db"
    svc = ProtocolService(storage_path=db)
    rec = svc.create_protocol(ProtocolCreateRequest(
        branch_id=2, patient_id=101, patient_name="Пациент DEMO", doctor_name="Врач", visit_date="2026-12-15",
        template_code="consultation", ai_assisted=True,
        fields=ProtocolFields(complaints="Периодическая головная боль"),
    ))
    assert rec.status == "draft" and rec.ai_assisted and rec.sync_status == "not_synced"
    edited = svc.update_protocol(rec.id, ProtocolUpdateRequest(
        fields=ProtocolFields(complaints="Периодическая головная боль, отредактировано врачом")))
    assert edited.fields.complaints.endswith("отредактировано врачом") and edited.ai_assisted
    reopened = ProtocolService(storage_path=db).get_protocol(rec.id)  # simulated restart
    assert reopened.fields.complaints.endswith("отредактировано врачом")
    assert reopened.status == "draft" and reopened.sync_status == "not_synced" and reopened.synced_to_mydoc is False


# ---------------------------------------------------------------- Appointments: doctor IDOR + idempotency
def test_doctor_cannot_cancel_or_reschedule_appointment_of_foreign_branch():
    calls = []

    def h(req):
        calls.append((req.method, req.url.path, dict(req.url.params)))
        if req.method == "GET" and req.url.path.endswith("/journal"):
            # The appointment exists, but in branch 19 (not in the doctor's allowlist).
            if req.url.params.get("branch_id") == "2":
                return _ok([])
            return _ok([{"id": 555, "branch_id": 19, "patient_id": 7}])
        return _ok({"id": 555})
    c = _client(h)
    doc = _token(branches=(2,))
    # Spoofed branch_id=2 for an appointment that lives in branch 19 -> 403 and NO mutating call.
    assert c.delete("/api/v1/appointments/555?branch_id=2", headers=doc).status_code == 403
    assert c.patch("/api/v1/appointments/555", headers=doc, json={
        "day": "2026-12-20", "time_from": "10:00", "master_id": 5, "service_ids": "10", "branch_id": 2}).status_code == 403
    # Branch outside allowlist -> 403 before any upstream call.
    assert c.delete("/api/v1/appointments/555?branch_id=19", headers=doc).status_code == 403
    assert c.delete("/api/v1/appointments/555", headers=doc).status_code == 403
    assert not [x for x in calls if x[0] in ("DELETE", "PATCH")]


def test_doctor_can_cancel_appointment_in_own_branch_and_patient_is_notified():
    calls = []

    def h(req):
        calls.append(req.method)
        if req.method == "GET":
            return _ok([{"id": 555, "branch_id": 2, "patient_id": 101}])
        return _ok({"id": 555, "status": 0})
    c = _client(h)
    assert c.delete("/api/v1/appointments/555?branch_id=2", headers=_token()).status_code == 200
    assert "DELETE" in calls
    notes = c.get("/api/v1/notifications", headers=_token(role="patient", patient_id=101)).json()
    assert notes["data"][0]["kind"] == "booking_cancelled"
    assert notes["data"][0]["channel_whatsapp"] == "not_configured"


def test_patient_cannot_cancel_foreign_appointment():
    def h(req):
        if req.method == "GET":
            return _ok([{"id": 555, "branch_id": 2, "patient_id": 999}])
        return _ok({"id": 555})
    r = _client(h).delete("/api/v1/appointments/555?branch_id=2", headers=_token(role="patient", patient_id=101))
    assert r.status_code == 403


BOOK = {"branch_id": 2, "master_id": 435, "service_ids": "9370", "day": "2026-12-20",
        "time_from": "10:00", "country_id": 1, "source": 54}


def test_booking_idempotency_prevents_duplicate_post():
    posts = []

    def h(req):
        if req.method == "POST":
            posts.append(1)
            return _ok({"id": 9001, "token": "secret-record-token", "day": "2026-12-20", "time_from": "10:00", "patient_id": 101})
        return _ok([])
    c = _client(h)
    hdr = {**_token(role="patient", patient_id=101), "Idempotency-Key": "booking-abc-12345"}
    r1 = c.post("/api/v1/appointments", headers=hdr, json=BOOK)
    r2 = c.post("/api/v1/appointments", headers=hdr, json=BOOK)
    assert r1.status_code == r2.status_code == 200
    assert len(posts) == 1 and r2.json()["idempotent_replay"] is True
    assert "token" not in r1.json()["data"]  # MyDoc record token never forwarded
    notes = c.get("/api/v1/notifications", headers=_token(role="patient", patient_id=101)).json()
    assert [n["kind"] for n in notes["data"]] == ["booking_created"]
    other = c.get("/api/v1/notifications", headers=_token(role="patient", patient_id=202)).json()
    assert other["data"] == []


def test_booking_without_confirmed_id_is_not_reported_as_success():
    r = _client(lambda req: _ok({"message": "ok"})).post(
        "/api/v1/appointments", headers=_token(role="patient", patient_id=101), json=BOOK)
    assert r.status_code == 502 and r.json()["ok"] is False


def test_failed_booking_can_be_retried_with_same_key():
    state = {"n": 0}

    def h(req):
        state["n"] += 1
        if state["n"] == 1:
            raise httpx.ConnectError("down", request=req)
        return _ok({"id": 9002})
    c = _client(h)
    hdr = {**_token(role="patient", patient_id=101), "Idempotency-Key": "booking-retry-1"}
    assert c.post("/api/v1/appointments", headers=hdr, json=BOOK).status_code == 502
    assert c.post("/api/v1/appointments", headers=hdr, json=BOOK).status_code == 200


# ---------------------------------------------------------------- Local sections & isolation
@pytest.fixture
def demo_patient_101(monkeypatch):
    monkeypatch.setenv("DEMO_PATIENT_ID", "101")
    from app.core.config import get_settings
    get_settings.cache_clear()


def test_synthetic_records_only_for_official_test_patient(demo_patient_101):
    c = _client()
    doc = _token(branches=(2,))
    assert c.get("/api/v1/records/lab-results?branch_id=2&patient_id=101", headers=doc).json()["data"]
    # Another (real) patient card: no invented results, honest empty state.
    assert c.get("/api/v1/records/lab-results?branch_id=2&patient_id=555", headers=doc).json()["data"] == []
    assert c.get("/api/v1/records/media?branch_id=2&patient_id=555", headers=doc).json()["data"] == []


def test_local_records_are_marked_demo_and_isolated_by_branch(demo_patient_101):
    c = _client()
    pat = _token(role="patient", patient_id=101, branches=(2, 19))
    b2 = c.get("/api/v1/records/bonuses?branch_id=2", headers=pat).json()
    b19 = c.get("/api/v1/records/bonuses?branch_id=19", headers=pat).json()
    assert b2["source_system"] == "local" and "DEMO" in b2["demo_notice"]
    assert b2["balance"] != b19["balance"]
    assert all(i["branch_id"] == 2 and i["demo"] for i in b2["data"])
    assert all(i["branch_id"] == 19 for i in b19["data"])
    labs = c.get("/api/v1/records/lab-results?branch_id=2", headers=pat).json()["data"]
    assert labs and all(i["patient_id"] == 101 for i in labs)


def test_records_access_control(demo_patient_101):
    c = _client()
    pat = _token(role="patient", patient_id=101, branches=(2,))
    assert c.get("/api/v1/records/documents?branch_id=19", headers=pat).status_code == 403
    assert c.get("/api/v1/records/documents?branch_id=2&patient_id=202", headers=pat).status_code == 403
    assert c.get("/api/v1/records/documents", headers=pat).status_code == 422
    unbound = _token(role="patient", patient_id=None)
    assert c.get("/api/v1/records/documents?branch_id=2", headers=unbound).status_code == 403
    doc = _token(branches=(2,))
    assert c.get("/api/v1/records/payments?branch_id=2&patient_id=101", headers=doc).status_code == 403
    assert c.get("/api/v1/records/lab-results?branch_id=2&patient_id=101", headers=doc).status_code == 200
    assert c.get("/api/v1/records/lab-results?branch_id=19&patient_id=101", headers=doc).status_code == 403

    # Record-by-id and media file: owner only.
    media = c.get("/api/v1/records/media?branch_id=2", headers=pat).json()["data"]
    assert media and "file" not in media[0]["payload"]
    url = media[0]["payload"]["file_url"]
    f = c.get(url, headers=pat)
    assert f.status_code == 200 and f.content[:4] == b"\x89PNG"
    other = _token(role="patient", patient_id=202, branches=(2,))
    assert c.get(url, headers=other).status_code == 403
    assert c.get(f"/api/v1/records/item/{media[0]['id']}", headers=other).status_code == 403
    assert c.get(url).status_code == 401


def test_protocol_lifecycle_patient_visibility_and_notification(demo_patient_101):
    c = _client()
    doc = _token(branches=(2,))
    pat = _token(role="patient", patient_id=101, branches=(2,))
    base = {"branch_id": 2, "patient_id": 101, "patient_name": "Пациент DEMO", "doctor_name": "Врач",
            "visit_date": "2026-12-15", "template_code": "ultrasound", "fields": {"complaints": "Боль"}}
    created = c.post("/api/v1/protocols", headers=doc, json=base).json()
    assert created["status"] == "draft" and created["sync_status"] == "not_synced"
    assert created["template_type"] == "Протокол УЗИ" and created["source_system"] == "local"
    # Patient never sees drafts.
    assert c.get("/api/v1/protocols?branch_id=2", headers=pat).json() == []
    assert c.get(f"/api/v1/protocols/{created['id']}", headers=pat).status_code == 404
    # Patient cannot author protocols; doctor of another branch cannot edit.
    assert c.post("/api/v1/protocols", headers=pat, json=base).status_code == 403
    assert c.put(f"/api/v1/protocols/{created['id']}", headers=_token(branches=(19,)), json={"status": "completed_local"}).status_code == 403
    done = c.put(f"/api/v1/protocols/{created['id']}", headers=doc, json={"status": "completed_local"}).json()
    assert done["status"] == "completed_local"
    assert [p["id"] for p in c.get("/api/v1/protocols?branch_id=2", headers=pat).json()] == [created["id"]]
    kinds = [n["kind"] for n in c.get("/api/v1/notifications", headers=pat).json()["data"]]
    assert kinds == ["protocol_ready"]
    docs = c.get("/api/v1/records/documents?branch_id=2", headers=pat).json()["data"]
    assert docs[0]["protocol_id"] == created["id"] and docs[0]["demo"] is False
    # Filters
    assert len(c.get("/api/v1/protocols?branch_id=2&status=draft", headers=doc).json()) == 0
    assert len(c.get("/api/v1/protocols?branch_id=2&template_code=ultrasound", headers=doc).json()) == 1
    assert len(c.get("/api/v1/protocols/templates", headers=doc).json()["data"]) == 4


def test_bound_doctor_identity_is_enforced_on_protocols():
    c = _client()
    doc5 = _token(doctor_id=5)
    body = {"branch_id": 2, "patient_name": "P", "doctor_id": 99, "doctor_name": "X", "visit_date": "2026-12-15"}
    rec = c.post("/api/v1/protocols", headers=doc5, json=body).json()
    assert rec["doctor_id"] == 5
    assert c.put(f"/api/v1/protocols/{rec['id']}", headers=_token(doctor_id=6), json={"status": "prepared"}).status_code == 403


def test_notifications_mark_read_scoped_to_recipient():
    c = _client()
    doc = _token()
    base = {"branch_id": 2, "patient_id": 101, "patient_name": "P", "doctor_name": "D", "visit_date": "2026-12-15",
            "status": "completed_local"}
    c.post("/api/v1/protocols", headers=doc, json=base)
    pat = _token(role="patient", patient_id=101)
    assert c.get("/api/v1/notifications", headers=pat).json()["unread"] == 1
    assert c.post("/api/v1/notifications/read", headers=_token(role="patient", patient_id=202), json={}).json()["updated"] == 0
    assert c.post("/api/v1/notifications/read", headers=pat, json={}).json()["updated"] == 1
    assert c.get("/api/v1/notifications", headers=pat).json()["unread"] == 0


# ---------------------------------------------------------------- SQLite migration & patient binding
def test_v1_database_is_migrated_with_backup(tmp_path):
    db = tmp_path / "legacy.db"
    conn = sqlite3.connect(db)
    conn.executescript("""
    CREATE TABLE local_protocols (id TEXT PRIMARY KEY, branch_id INTEGER NOT NULL, appointment_id INTEGER,
      smart_visit_id TEXT, patient_id INTEGER, patient_name TEXT NOT NULL, doctor_id INTEGER, doctor_name TEXT NOT NULL,
      visit_date TEXT NOT NULL, template_type TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'prepared', 'completed')),
      fields_json TEXT NOT NULL, synced_to_mydoc INTEGER NOT NULL DEFAULT 0 CHECK (synced_to_mydoc = 0),
      disclaimer TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
    INSERT INTO local_protocols VALUES ('p1', 2, NULL, NULL, 1, 'A', NULL, 'D', '2026-12-01', 'УЗИ брюшной полости',
      'completed', '{}', 0, 'x', '2026-12-01 10:00:00', '2026-12-01 10:00:00');
    """)
    conn.commit()
    conn.close()
    rec = ProtocolService(storage_path=db).get_protocol("p1")
    assert rec.status == "completed_local" and rec.template_code == "ultrasound" and rec.sync_status == "not_synced"
    assert list(Path(tmp_path).glob("legacy.db.pre-v2-*.bak"))
    assert sqlite3.connect(db).execute("PRAGMA user_version").fetchone()[0] == 2


@pytest.mark.parametrize(
    "configured,patients,expected",
    [
        (169, [{"id": 169, "phone": "77777888888"}], 169),          # verified binding
        (169, [{"id": 169, "phone": "77010000000"}], None),         # phone mismatch -> unbound
        (169, [], None),                                             # card not found -> unbound
        (None, [{"id": 5, "phone": "77777888888"}], 5),             # unique phone match
        (None, [{"id": 5, "phone": "77777888888"}, {"id": 6, "phone": "77777888888"}], None),  # ambiguous
    ],
)
def test_patient_binding_on_login(monkeypatch, configured, patients, expected):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("MYDOC_API_TOKEN", "t")
    monkeypatch.setenv("DEMO_PATIENT_PHONE", "+77777888888")
    monkeypatch.setenv("DEMO_PATIENT_PASSWORD", "pw-local-only")
    monkeypatch.setenv("DEMO_PATIENT_ID", "" if configured is None else str(configured))
    from app.core.config import get_settings
    get_settings.cache_clear()

    def h(req):
        if req.url.path.endswith("/branches"):
            return _ok([{"id": 2}])
        return _ok(patients)
    c = _client(h)
    r = c.post("/api/v1/auth/demo-login", json={"role": "patient", "phone": "+7 777 788 88 88", "password": "pw-local-only"})
    assert r.status_code == 200, r.text
    assert r.json()["patient_id"] == expected


def test_doctor_schedule_is_scoped_to_one_almaty_day():
    seen = {}

    def h(req):
        seen.setdefault(req.url.path.rsplit("/", 1)[-1], dict(req.url.params))
        return _ok([])
    r = _client(h).get("/api/v1/doctor/schedule?branch_id=2&day=2026-12-15", headers=_token())
    assert r.status_code == 200 and r.json()["data"]["day"] == "2026-12-15"
    # 2026-12-15 00:00 Asia/Almaty (UTC+5) == 2026-12-14 19:00 UTC
    assert seen["worktime"]["day"] == "1797274800"
    assert seen["journal"]["day"] == "2026-12-15"
    assert _client(h).get("/api/v1/doctor/schedule?branch_id=2&day=bad", headers=_token()).status_code == 422


def test_mydoc_time_of_day_offsets_are_not_shifted_by_timezone():
    from app.utils.time_utils import ts_to_almaty_date, ts_to_almaty_time
    # Real payload of appointment booked for 2026-12-15 14:00 (Asia/Almaty)
    assert ts_to_almaty_date(1797274800) == "2026-12-15"
    assert ts_to_almaty_time(50400) == "14:00" and ts_to_almaty_time(51600) == "14:20"
    assert ts_to_almaty_time(28800) == "08:00"
    assert ts_to_almaty_time(86400) == "24:00"
    # Full epoch (format of the documentation examples) still converts in Asia/Almaty
    assert ts_to_almaty_time(1797328800) == "15:00"
    assert ts_to_almaty_time(0) is None and ts_to_almaty_time(None) is None


def test_ai_same_sentence_copied_into_many_fields_is_deduplicated():
    phrase = "При осмотре зев гиперемирован"
    text = f"Жалобы на боль в горле два дня. {phrase}. Повторный осмотр через три дня."
    prov = MockProvider({**EMPTY_DRAFT, "complaints": "Жалобы на боль в горле два дня", "objective_exam": phrase,
                         "examination_results": phrase, "doctor_conclusion": phrase})
    body = _structure(_client(ai_service=_ai(prov)), text=text).json()
    assert body["draft"]["objective_exam"] == phrase
    assert body["draft"]["examination_results"] == "" and body["draft"]["doctor_conclusion"] == ""
    assert set(body["removed_fields"]) == {"examination_results", "doctor_conclusion"}


def test_ai_doctor_todo_phrases_are_not_field_content():
    prov = MockProvider({**EMPTY_DRAFT, "complaints": "Периодическая головная боль",
                         "doctor_conclusion": "Необходимо внести результаты осмотра и рекомендации."})
    body = _structure(_client(ai_service=_ai(prov))).json()
    assert body["draft"]["doctor_conclusion"] == "" and body["removed_fields"] == ["doctor_conclusion"]
    assert body["draft"]["complaints"] == "Периодическая головная боль"


def test_access_log_redacts_patient_identifiers_in_query():
    import logging
    from app.core.logging import AccessLogRedactFilter, redact_url
    assert redact_url("/api/v1/patients?branch_id=2&phone=77777888888&limit=30") == \
        "/api/v1/patients?branch_id=2&phone=***&limit=30"
    assert redact_url("/api/v1/patients?iin=920515300123&fio=Иванов") == "/api/v1/patients?iin=***&fio=***"
    rec = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, '%s - "%s %s HTTP/%s" %d',
                            ("127.0.0.1:1", "GET", "/api/v1/patients?phone=77777888888", "1.1", 200), None)
    AccessLogRedactFilter().filter(rec)
    assert "77777888888" not in rec.getMessage() and "phone=***" in rec.getMessage()
