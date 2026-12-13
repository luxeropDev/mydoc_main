"""Security regression suite: run on every change (`pytest tests/test_security_regression.py`)."""
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import (
    SessionContext,
    issue_session_token,
    revoke_session_token,
    validate_security_config,
    verify_session_token,
)
from app.core.exceptions import AppError
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.main import create_app

STRONG = "A9x!kL2#mP8$qR5%tV1^wZ4&bN7*cF0@jH3"


def _tok(role="doctor", *, patient_id=None, doctor_id=None, branches=(1,)):
    return issue_session_token(
        SessionContext(
            role=role, display_name="T", phone_masked="+7***", patient_id=patient_id,
            doctor_id=doctor_id, allowed_branch_ids=list(branches), exp=int(time.time()) + 600,
        )
    )


def _env(data):
    return {"IsSuccess": True, "Error": None, "Data": data, "Pagination": None}


def _client_for(handler, **kw):
    app = create_app()
    s = Settings(_env_file=None, mydoc_api_token="t-123", mydoc_rate_limit_interval_sec=0.0)
    app.dependency_overrides[get_mydoc_client] = lambda: MyDocClient(settings=s, transport=httpx.MockTransport(handler))
    return TestClient(app, **kw)


# ---------- Demo auth / environment isolation ----------
def test_production_forces_demo_off_and_rejects_explicit_enable():
    s = Settings(_env_file=None, app_env="production", session_secret=STRONG)
    assert s.demo_auth_effective is False and s.quick_login_effective is False and s.docs_effective is False
    validate_security_config(s)
    with pytest.raises(RuntimeError):
        validate_security_config(Settings(_env_file=None, app_env="production", session_secret=STRONG, demo_auth_enabled=True))


def test_unknown_env_is_treated_as_production():
    assert Settings(_env_file=None, app_env="prod-ish").is_production
    assert Settings(_env_file=None, app_env="").is_production


def test_production_without_secret_refuses_startup(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_SECRET", "")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError):
        create_app()


def test_production_wildcard_cors_refused():
    with pytest.raises(RuntimeError):
        validate_security_config(Settings(_env_file=None, app_env="production", session_secret=STRONG, cors_allow_origins="*"))


def test_production_login_and_quick_demo_blocked(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_SECRET", STRONG)
    monkeypatch.setenv("DEMO_AUTH_ENABLED", "")
    get_settings.cache_clear()
    app = create_app()
    c = TestClient(app)
    for body in (
        {"role": "doctor", "phone": "+77015551234", "quick_demo": True},
        {"role": "doctor", "phone": "+77015551234", "password": "demo-doctor-pass"},
    ):
        r = c.post("/api/v1/auth/demo-login", json=body)
        assert r.status_code == 403 and "session_token" not in r.text
    assert c.get("/api/v1/auth/demo-hints").status_code == 404
    assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
    assert c.get("/health").json() == {"status": "ok", "service": "mydoc-connected-care-bff"}


def test_quick_demo_disabled_by_flag_in_demo_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("DEMO_QUICK_LOGIN_ENABLED", "false")
    get_settings.cache_clear()
    c = TestClient(create_app())
    r = c.post("/api/v1/auth/demo-login", json={"role": "doctor", "phone": "+77015551234", "quick_demo": True})
    assert r.status_code == 401


def test_login_no_account_enumeration_and_lockout(monkeypatch):
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("LOGIN_MAX_FAILURES", "3")
    get_settings.cache_clear()
    c = TestClient(create_app())
    known = {"role": "doctor", "phone": "+77015551234"}
    unknown = {"role": "doctor", "phone": "+77019999999"}
    cases = [
        {**known, "password": "wrong"}, {**known, "password": ""}, {**known},
        {**unknown, "password": "wrong"}, {**unknown, "quick_demo": True},
    ]
    seen = set()
    for body in cases:
        r = c.post("/api/v1/auth/demo-login", json=body)
        seen.add((r.status_code, r.json()["code"], r.json()["message"]))
    assert len(seen) == 1 and next(iter(seen))[0] == 401
    # lockout after repeated failures, even for the correct password afterwards
    for _ in range(3):
        c.post("/api/v1/auth/demo-login", json={**known, "password": "bad"})
    r = c.post("/api/v1/auth/demo-login", json={**known, "password": "demo-doctor-pass"})
    assert r.status_code == 429 and "session_token" not in r.text


def test_role_cannot_be_chosen_by_client_token_forgery():
    tok = _tok("patient", patient_id=5)
    payload, sig = tok.split(".")[1], tok.split(".")[2]
    import base64, json
    forged = json.loads(base64.urlsafe_b64decode(payload + "=="))
    forged["role"] = "doctor"
    bad = base64.urlsafe_b64encode(json.dumps(forged).encode()).rstrip(b"=").decode()
    with pytest.raises(AppError):
        verify_session_token(f"mdc1.{bad}.{sig}")


def test_branch_allowlist_narrows_never_widens(monkeypatch):
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("MYDOC_API_TOKEN", "t-123")
    monkeypatch.setenv("DEMO_DOCTOR_BRANCH_IDS", "2,99")
    get_settings.cache_clear()
    c = _client_for(lambda r: httpx.Response(200, json=_env([{"id": 1}, {"id": 2}, {"id": 3}])))
    r = c.post("/api/v1/auth/demo-login", json={"role": "doctor", "phone": "+77015551234", "quick_demo": True})
    assert r.status_code == 200
    assert r.json()["allowed_branch_ids"] == [2]  # 99 not in subscriber -> not added


# ---------- Authorization ----------
def test_services_without_branch_do_not_leak_other_branches():
    rows = [{"id": 1, "branch_id": 1, "name": "A"}, {"id": 2, "branch_id": 7, "name": "B"}]
    c = _client_for(lambda r: httpx.Response(200, json=_env(rows)))
    for path in ("/api/v1/services", "/api/v1/service-categories"):
        r = c.get(path, headers={"Authorization": _tok("patient", patient_id=5)})
        assert r.status_code == 200
        assert [x["id"] for x in r.json()["data"]] == [1]


def test_cross_branch_access_denied_two_branches():
    c = _client_for(lambda r: httpx.Response(200, json=_env([])))
    h = {"Authorization": _tok("doctor", doctor_id=1, branches=(1,))}
    for url in ("/api/v1/doctor/staff?branch_id=2", "/api/v1/doctor/schedule?branch_id=2",
                "/api/v1/patients?branch_id=2", "/api/v1/journal?branch_id=2",
                "/api/v1/booking/staff?branch_id=2", "/api/v1/branches/2"):
        r = c.get(url, headers=h)
        assert r.status_code == 403 and r.json()["code"] == "FORBIDDEN_BRANCH", url


def test_cancel_and_reschedule_require_branch():
    calls = []
    def handler(req):
        calls.append(req.method)
        return httpx.Response(200, json=_env({}))
    c = _client_for(handler)
    h = {"Authorization": _tok("doctor", doctor_id=1, branches=(1,))}
    assert c.delete("/api/v1/appointments/10", headers=h).status_code == 403
    assert c.delete("/api/v1/appointments/10?branch_id=2", headers=h).status_code == 403
    r = c.patch("/api/v1/appointments/10", headers=h, json={"day": "2026-12-20", "time_from": "10:00", "master_id": 1, "service_ids": "1"})
    assert r.status_code == 403
    assert "DELETE" not in calls and "PATCH" not in calls


def test_patient_cannot_call_doctor_endpoints_or_use_foreign_ids():
    c = _client_for(lambda r: httpx.Response(200, json=_env([])))
    h = {"Authorization": _tok("patient", patient_id=5)}
    assert c.get("/api/v1/patients?branch_id=1", headers=h).status_code == 403
    assert c.get("/api/v1/doctor/schedule?branch_id=1", headers=h).status_code == 403
    assert c.get("/api/v1/journal?branch_id=1&patient_id=6", headers=h).status_code == 403
    assert c.get("/api/v1/payments/checks?branch_id=1&patient_id=6", headers=h).status_code == 403
    assert c.post("/api/v1/protocols", headers=h, json={}).status_code == 403


def test_unbound_patient_cannot_book_or_read():
    c = _client_for(lambda r: httpx.Response(200, json=_env({})))
    h = {"Authorization": _tok("patient", patient_id=None)}
    r = c.get("/api/v1/journal?branch_id=1", headers=h)
    assert r.status_code == 403 and r.json()["code"] == "PATIENT_IDENTITY_REQUIRED"
    body = {"branch_id": 1, "master_id": 1, "day": "2026-12-20", "time_from": "10:00", "service_ids": "1"}
    assert c.post("/api/v1/appointments", headers=h, json=body).status_code in (403, 422)


def test_missing_or_garbage_auth_rejected():
    c = _client_for(lambda r: httpx.Response(200, json=_env([])))
    for h in ({}, {"Authorization": "Bearer"}, {"Authorization": "mdc1.a.b"}, {"Authorization": "x"}):
        assert c.get("/api/v1/branches", headers=h).status_code == 401


# ---------- Sessions ----------
def test_revoked_token_rejected_and_survives_restart(tmp_path):
    from app.core import security
    db = tmp_path / "t.db"
    tok = _tok()
    security.reset_revocation_store(db)
    verify_session_token(tok, db_path=db)
    revoke_session_token(tok, db_path=db)
    security.reset_revocation_store(db)  # simulate backend restart (new store object, same file)
    with pytest.raises(AppError) as e:
        verify_session_token(tok, db_path=db)
    assert e.value.code == "SESSION_REVOKED"
    security.reset_revocation_store()


def test_expired_session_rejected():
    tok = issue_session_token(SessionContext(role="doctor", display_name="x", phone_masked="m", allowed_branch_ids=[1], exp=int(time.time()) - 5))
    with pytest.raises(AppError) as e:
        verify_session_token(tok)
    assert e.value.code == "SESSION_EXPIRED"


# ---------- HTTP hardening / logging ----------
def test_headers_request_id_and_no_stacktrace():
    c = _client_for(lambda r: httpx.Response(200, json=_env([])))
    r = c.get("/health", headers={"X-Request-ID": "bad id\r\n"})
    assert r.headers["x-content-type-options"] == "nosniff" and len(r.headers["x-request-id"]) >= 8
    assert "rate_limit_interval_sec" not in r.json()
    r = c.get("/health", headers={"X-Request-ID": "abcdef123456"})
    assert r.headers["x-request-id"] == "abcdef123456"


def test_default_bind_is_loopback():
    assert Settings(_env_file=None).app_host == "127.0.0.1"


def test_no_retry_for_mutating_requests_and_secrets_not_in_errors():
    n = {"post": 0}
    def handler(req):
        if req.method == "POST":
            n["post"] += 1
            return httpx.Response(500, json={"IsSuccess": False, "Error": "boom", "Data": None})
        return httpx.Response(200, json=_env([]))
    s = Settings(_env_file=None, mydoc_api_token="SECRET-TOKEN-XYZ", mydoc_rate_limit_interval_sec=0.0)
    import asyncio
    client = MyDocClient(settings=s, transport=httpx.MockTransport(handler))
    with pytest.raises(Exception) as e:
        asyncio.run(client.post("appointments", {"a": 1}))
    assert n["post"] == 1 and "SECRET-TOKEN-XYZ" not in str(e.value)


def test_local_db_not_tracked_by_git():
    import subprocess, pathlib
    root = pathlib.Path(__file__).resolve().parents[2]
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout
    assert ".db" not in "".join(l for l in out.splitlines() if l.startswith("backend/data/") and not l.endswith(".gitkeep"))
