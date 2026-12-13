from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import time
import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import AppError, MyDocUpstreamError
from app.core.security import (
    SessionContext,
    assert_branch_access,
    issue_session_token,
    reset_revocation_store,
    revoke_session_token,
    validate_security_config,
    verify_session_token,
)
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.integrations.response_parser import parse_mydoc_response
from app.main import create_app
from app.schemas.smart_visit import SmartVisitAnswers
from app.services.smart_visit_service import build_structured_brief
from app.services.sqlite_store import LocalSQLiteStore


def _make_token(
    role: str,
    *,
    patient_id: int | None = None,
    doctor_id: int | None = None,
    branches: list[int] | None = None,
    jti: str | None = None,
) -> str:
    ctx = SessionContext(
        role=role,  # type: ignore[arg-type]
        display_name="Test User",
        phone_masked="+7 (777) ***-**-88",
        patient_id=patient_id,
        doctor_id=doctor_id,
        allowed_branch_ids=branches if branches is not None else [2],
        exp=int(time.time()) + 3600,
        jti=jti,
    )
    return issue_session_token(ctx)


# --- 1. Branch Access Fail-Closed Tests ---

def test_assert_branch_access_fail_closed():
    ctx_ok = SessionContext(
        role="patient",
        display_name="P",
        phone_masked="+7 (777) ***-**-88",
        patient_id=101,
        allowed_branch_ids=[2, 5],
        exp=int(time.time()) + 3600,
    )
    # Allowed branch passes
    assert_branch_access(ctx_ok, 2)
    assert_branch_access(ctx_ok, 5)

    # Forbidden & unknown branch rejected
    for bad_branch in (999, 0, -1):
        with pytest.raises(AppError) as exc:
            assert_branch_access(ctx_ok, bad_branch)
        assert exc.value.status_code == 403
        assert exc.value.code == "FORBIDDEN_BRANCH"

    # Empty allowed_branch_ids MUST fail-closed (never fail-open!)
    ctx_empty = SessionContext(
        role="doctor",
        display_name="D",
        phone_masked="+7 (701) ***-**-34",
        doctor_id=1,
        allowed_branch_ids=[],
        exp=int(time.time()) + 3600,
    )
    with pytest.raises(AppError) as exc_empty:
        assert_branch_access(ctx_empty, 2)
    assert exc_empty.value.status_code == 403

    with pytest.raises(AppError) as exc_empty_none:
        assert_branch_access(ctx_empty, None)
    assert exc_empty_none.value.status_code == 403

    # Missing session context -> 401
    with pytest.raises(AppError) as exc_no_session:
        assert_branch_access(None, 2)
    assert exc_no_session.value.status_code == 401
    assert exc_no_session.value.code == "UNAUTHORIZED"


def test_branch_access_routes_and_public_dictionaries():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.rstrip("/")
        if path.endswith("/countries"):
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 1, "code": "KZ"}], "Pagination": None})
        if path.endswith("/patientsources"):
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 5, "name": "App"}], "Pagination": None})
        if path.endswith("/branches"):
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [{"id": 2}, {"id": 99}], "Pagination": None})
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    mock_client = MyDocClient(
        settings=Settings(mydoc_api_token="raw-tok", mydoc_rate_limit_interval_sec=0.0),
        transport=httpx.MockTransport(handler),
    )
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client
    client = TestClient(app)

    # Empty allowed_branch_ids -> blocked on branch-scoped endpoints
    empty_doc = {"Authorization": f"Bearer {_make_token('doctor', doctor_id=5, branches=[])}"}
    assert client.get("/api/v1/branches", headers=empty_doc).status_code == 403
    assert client.get("/api/v1/branches/2", headers=empty_doc).status_code == 403
    assert client.get("/api/v1/doctor/schedule?branch_id=2", headers=empty_doc).status_code == 403
    assert client.get("/api/v1/services?branch_id=2", headers=empty_doc).status_code == 403

    # Global reference dictionaries remain accessible to authenticated sessions
    assert client.get("/api/v1/meta/countries", headers=empty_doc).status_code == 200
    assert client.get("/api/v1/meta/patient-sources", headers=empty_doc).status_code == 200

    # Doctor with branch [2] cannot access branch 99
    doc_b2 = {"Authorization": f"Bearer {_make_token('doctor', doctor_id=5, branches=[2])}"}
    r_branches = client.get("/api/v1/branches", headers=doc_b2)
    assert r_branches.status_code == 200
    assert [b["id"] for b in r_branches.json()["data"]] == [2]
    assert client.get("/api/v1/doctor/schedule?branch_id=99", headers=doc_b2).status_code == 403

    # Patient with branch [2] cannot access branch 99
    pat_b2 = {"Authorization": f"Bearer {_make_token('patient', patient_id=101, branches=[2])}"}
    assert client.get("/api/v1/booking/services?branch_id=99", headers=pat_b2).status_code == 403


# --- 2. POST /appointments Patient Binding Regression Tests ---

def test_create_appointment_patient_binding_and_doctor_flows():
    upstream_posts: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path.rstrip("/").endswith("/appointments"):
            body = json.loads(request.content.decode("utf-8"))
            upstream_posts.append(body)
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": {"id": 777, "patient_id": body.get("cl_id", 555), "day": body["day"]},
                    "Pagination": None,
                },
            )
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    mock_client = MyDocClient(
        settings=Settings(mydoc_api_token="raw-tok", mydoc_rate_limit_interval_sec=0.0),
        transport=httpx.MockTransport(handler),
    )
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client
    client = TestClient(app)

    base_payload = {
        "branch_id": 2,
        "master_id": 15,
        "service_ids": "101",
        "day": "2026-12-20",
        "time_from": "10:00",
        "country_id": 1,
        "source": 5,
    }
    scenario_b_fields = {
        "cl_name": "Чужой Человек",
        "cl_dob": "15.05.1990",
        "cl_sex": "1",
        "cl_phone": "77771234567",
        "cl_resident": 1,
        "cl_iin": "900515300123",
    }

    pat_headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=101, branches=[2])}"}
    pat_unbound_headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=None, branches=[2])}"}
    doc_headers = {"Authorization": f"Bearer {_make_token('doctor', doctor_id=5, branches=[2])}"}

    # 1. Patient books self without cl_id -> server binds cl_id=101
    upstream_posts.clear()
    r1 = client.post("/api/v1/appointments", headers=pat_headers, json=base_payload)
    assert r1.status_code == 200
    assert len(upstream_posts) == 1
    assert upstream_posts[0]["cl_id"] == 101

    # 2. Patient books self with own cl_id=101 -> 200
    upstream_posts.clear()
    r2 = client.post("/api/v1/appointments", headers=pat_headers, json={**base_payload, "cl_id": 101})
    assert r2.status_code == 200
    assert len(upstream_posts) == 1
    assert upstream_posts[0]["cl_id"] == 101

    # 3. Patient spoofs foreign cl_id=202 -> 403, MyDoc NOT called
    upstream_posts.clear()
    r3 = client.post("/api/v1/appointments", headers=pat_headers, json={**base_payload, "cl_id": 202})
    assert r3.status_code == 403
    assert upstream_posts == []

    # 4. Patient omits cl_id and sends foreign Scenario B PII -> 403, MyDoc NOT called
    upstream_posts.clear()
    r4 = client.post("/api/v1/appointments", headers=pat_headers, json={**base_payload, **scenario_b_fields})
    assert r4.status_code == 403
    assert upstream_posts == []

    # 5. Patient sends own cl_id PLUS foreign cl_name/cl_phone -> 403, MyDoc NOT called
    upstream_posts.clear()
    r5 = client.post(
        "/api/v1/appointments",
        headers=pat_headers,
        json={**base_payload, "cl_id": 101, "cl_name": "Чужой", "cl_phone": "77771234567"},
    )
    assert r5.status_code == 403
    assert upstream_posts == []

    # 6. Patient with patient_id=None -> 403 (both without cl_id and with Scenario B), MyDoc NOT called
    upstream_posts.clear()
    assert client.post("/api/v1/appointments", headers=pat_unbound_headers, json=base_payload).status_code == 403
    assert client.post("/api/v1/appointments", headers=pat_unbound_headers, json={**base_payload, **scenario_b_fields}).status_code == 403
    assert upstream_posts == []

    # 7. Doctor creates appointment in allowed branch (Scenario A & Scenario B) -> 200
    upstream_posts.clear()
    r7a = client.post("/api/v1/appointments", headers=doc_headers, json={**base_payload, "cl_id": 202})
    assert r7a.status_code == 200
    r7b = client.post("/api/v1/appointments", headers=doc_headers, json={**base_payload, **scenario_b_fields})
    assert r7b.status_code == 200
    assert len(upstream_posts) == 2

    # 8. Doctor creates appointment in forbidden branch -> 403, MyDoc NOT called
    upstream_posts.clear()
    r8 = client.post("/api/v1/appointments", headers=doc_headers, json={**base_payload, "branch_id": 99, "cl_id": 202})
    assert r8.status_code == 403
    assert upstream_posts == []

    # 9. Doctor omits both cl_id and Scenario B fields -> 422, MyDoc NOT called
    upstream_posts.clear()
    r9 = client.post("/api/v1/appointments", headers=doc_headers, json=base_payload)
    assert r9.status_code == 422
    assert upstream_posts == []

    # 10. Missing required fields -> 422, MyDoc NOT called
    upstream_posts.clear()
    r10 = client.post("/api/v1/appointments", headers=doc_headers, json={"branch_id": 2})
    assert r10.status_code == 422
    assert upstream_posts == []


# --- 3. list_reviews() Bug Fix & Privacy Tests ---

def test_list_reviews_patient_doctor_empty_and_errors():
    mode = {"behavior": "data"}

    def handler(request: httpx.Request) -> httpx.Response:
        if mode["behavior"] == "empty":
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})
        if mode["behavior"] == "404":
            return httpx.Response(404, json={"IsSuccess": False, "Error": "Not found"})
        if mode["behavior"] == "500":
            return httpx.Response(500, json={"IsSuccess": False, "Error": "Server error"})
        return httpx.Response(
            200,
            json={
                "IsSuccess": True,
                "Error": None,
                "Data": [
                    {
                        "id": 1,
                        "branch_id": 2,
                        "master_id": 5,
                        "rating": 5,
                        "comment": "Отличный врач!",
                        "patient_id": 202,
                        "patient_fio": "Секретный Пациент",
                        "phone": "77771112233",
                        "iin": "900101300123",
                    },
                    {
                        "id": 2,
                        "branch_id": 99,
                        "master_id": 6,
                        "rating": 4,
                        "comment": "Другой филиал",
                    },
                ],
                "Pagination": None,
            },
        )

    mock_client = MyDocClient(
        settings=Settings(mydoc_api_token="raw-tok", mydoc_rate_limit_interval_sec=0.0),
        transport=httpx.MockTransport(handler),
    )
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client
    client = TestClient(app)

    pat_headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=None, branches=[2])}"}
    doc_headers = {"Authorization": f"Bearer {_make_token('doctor', doctor_id=5, branches=[2])}"}

    # Patient (even without patient_id) gets clinic reviews for allowed branch, WITHOUT other patient's PII
    r_pat = client.get("/api/v1/reviews?branch_id=2", headers=pat_headers)
    assert r_pat.status_code == 200
    pat_data = r_pat.json()["data"]
    assert len(pat_data) == 1
    assert pat_data[0]["comment"] == "Отличный врач!"
    assert "phone" not in pat_data[0]
    assert "iin" not in pat_data[0]
    assert "patient_id" not in pat_data[0]
    assert "patient_fio" not in pat_data[0]

    # Doctor gets reviews without raw phone/iin and filtered to allowed branches when branch_id omitted
    r_doc = client.get("/api/v1/reviews", headers=doc_headers)
    assert r_doc.status_code == 200
    doc_data = r_doc.json()["data"]
    assert len(doc_data) == 1
    assert doc_data[0]["branch_id"] == 2
    assert "phone" not in doc_data[0]
    assert "iin" not in doc_data[0]

    # Empty list
    mode["behavior"] = "empty"
    mock_client.invalidate_cache("reviews")
    r_empty = client.get("/api/v1/reviews?branch_id=2", headers=pat_headers)
    assert r_empty.status_code == 200
    assert r_empty.json()["data"] == []

    # Upstream 404 -> graceful empty list
    mode["behavior"] = "404"
    mock_client.invalidate_cache("reviews")
    r_404 = client.get("/api/v1/reviews?branch_id=2", headers=pat_headers)
    assert r_404.status_code == 200
    assert r_404.json()["data"] == []

    # Upstream 500 -> 502 error
    mode["behavior"] = "500"
    mock_client.invalidate_cache("reviews")
    r_500 = client.get("/api/v1/reviews?branch_id=2", headers=pat_headers)
    assert r_500.status_code == 502


# --- 4. SESSION_SECRET Environment Separation Tests ---

def test_session_secret_production_enforcement_and_dev_isolation():
    # Production with empty secret -> RuntimeError
    with pytest.raises(RuntimeError):
        validate_security_config(Settings(_env_file=None, app_env="production", session_secret=""))

    # Production with short secret -> RuntimeError
    with pytest.raises(RuntimeError):
        validate_security_config(Settings(_env_file=None, app_env="production", session_secret="too-short-secret"))

    # Production with placeholder -> RuntimeError
    with pytest.raises(RuntimeError):
        validate_security_config(
            Settings(_env_file=None, app_env="production", session_secret="replace-with-strong-random-session-secret")
        )

    # Production embedding demo password -> RuntimeError
    with pytest.raises(RuntimeError):
        validate_security_config(
            Settings(
                _env_file=None,
                app_env="production",
                demo_patient_password="demo-patient-pass",
                session_secret="prefix-demo-patient-pass-suffix-1234567890",
            )
        )

    # Production with strong random secret -> succeeds
    strong_prod = Settings(
        _env_file=None,
        app_env="production",
        session_secret="A9x!kL2#mP8$qR5%tV1^wZ4&bN7*cF0@jH3",
    )
    validate_security_config(strong_prod)
    ctx = SessionContext(
        role="doctor",
        display_name="Doc",
        phone_masked="+7 (701) ***-**-34",
        allowed_branch_ids=[2],
        exp=int(time.time()) + 3600,
    )
    tok = issue_session_token(ctx, settings=strong_prod)
    verified = verify_session_token(tok, settings=strong_prod)
    assert verified.role == "doctor"

    # Dev ephemeral key is independent of demo passwords
    dev_a = Settings(_env_file=None, app_env="development", session_secret="", demo_patient_password="pass-a")
    dev_b = Settings(_env_file=None, app_env="development", session_secret="", demo_patient_password="pass-b")
    tok_dev = issue_session_token(ctx, settings=dev_a)
    assert verify_session_token(tok_dev, settings=dev_b).role == "doctor"


# --- 5. Persistent SQLite Token Revocation Tests ---

def test_persistent_token_revocation_restart_concurrency_and_cleanup(tmp_path: Path):
    db_path = tmp_path / "revocation_test.db"
    reset_revocation_store(db_path)
    try:
        ctx = SessionContext(
            role="patient",
            display_name="Айгерим",
            phone_masked="+7 (777) ***-**-88",
            patient_id=101,
            allowed_branch_ids=[2],
            exp=int(time.time()) + 3600,
            jti="tok-persist-1",
        )
        token = issue_session_token(ctx)
        assert verify_session_token(token, db_path=db_path).patient_id == 101

        # Revoke token
        revoke_session_token(token, db_path=db_path)

        # Verify raw token is NOT stored in SQLite (only hash)
        conn = sqlite3.connect(str(db_path))
        try:
            rows = conn.execute("SELECT token_hash, role, subject FROM revoked_tokens").fetchall()
            assert len(rows) == 1
            assert rows[0][0] != token
            assert len(rows[0][0]) == 64  # SHA-256 hex digest
            assert rows[0][1] == "patient"
            assert rows[0][2] == "patient:101"
        finally:
            conn.close()

        # Simulate backend restart by resetting in-memory store handle
        reset_revocation_store(None)
        with pytest.raises(AppError) as exc:
            verify_session_token(token, db_path=db_path)
        assert exc.value.status_code == 401
        assert exc.value.code == "SESSION_REVOKED"

        # Concurrent revocations
        tokens = [
            issue_session_token(ctx.model_copy(update={"jti": f"concurrent-{i}"}))
            for i in range(12)
        ]
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda t: revoke_session_token(t, db_path=db_path), tokens))
        for t in tokens:
            with pytest.raises(AppError) as exc_c:
                verify_session_token(t, db_path=db_path)
            assert exc_c.value.code == "SESSION_REVOKED"

        # Cleanup expired records
        store = LocalSQLiteStore(db_path)
        now_ts = int(time.time())
        store.revoke_token("expired-hash-1", role="patient", subject="p:1", expires_at=now_ts - 10, revoked_at=now_ts - 100)
        purged = store.purge_expired_revoked_tokens(now_ts)
        assert purged == 1
        assert not store.is_token_revoked("expired-hash-1")
    finally:
        reset_revocation_store(None)


# --- 6. Payment Checks Null Patient Leak & Upstream Error Tests ---

def test_payment_checks_does_not_leak_null_patient_id():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "IsSuccess": True,
                "Error": None,
                "Data": [
                    {"id": 1, "patient_id": 101, "branch_id": 2, "number": "CHK-OWN"},
                    {"id": 2, "patient_id": None, "branch_id": 2, "number": "CHK-ORPHAN"},
                    {"id": 3, "patient_id": 202, "branch_id": 2, "number": "CHK-OTHER"},
                ],
                "Pagination": None,
            },
        )

    mock_client = MyDocClient(
        settings=Settings(mydoc_api_token="raw-tok", mydoc_rate_limit_interval_sec=0.0),
        transport=httpx.MockTransport(handler),
    )
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = lambda: mock_client
    client = TestClient(app)

    pat_headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=101, branches=[2])}"}
    res = client.get("/api/v1/payments/checks?branch_id=2", headers=pat_headers)
    assert res.status_code == 200
    assert [c["number"] for c in res.json()["data"]] == ["CHK-OWN"]


def test_parse_mydoc_invalid_json_and_smart_visit_edge_cases():
    with pytest.raises(MyDocUpstreamError):
        parse_mydoc_response(200, None)
    with pytest.raises(MyDocUpstreamError):
        parse_mydoc_response(200, {"Data": []})  # missing IsSuccess

    # Smart Visit empty input -> deterministic placeholders, no invented diagnosis or treatment
    brief_empty = build_structured_brief(SmartVisitAnswers())
    assert brief_empty.reason_for_visit == "Не указана пациентом до приёма"
    assert len(brief_empty.items_to_clarify) == 5

    # Smart Visit long input preserved without inventing medical facts
    long_text = "Головная боль " * 50
    brief_long = build_structured_brief(SmartVisitAnswers(visit_reason="Осмотр", symptoms_own_words=long_text))
    assert brief_long.patient_complaints == long_text.strip()
