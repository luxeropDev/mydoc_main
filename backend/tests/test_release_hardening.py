"""Release hardening: public HTTPS demo (tunnel/VPS), minimal /health, clean-install DB init."""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app

STRONG_SECRET = "Zx9-kq2LmN7pQr4sTv6wXy8zAb1cDe3fGh5jK0"
STRONG_PATIENT_PWD = "pt-Very-Strong-9q7w"
STRONG_DOCTOR_PWD = "dr-Very-Strong-3k5m"


def _public_env(monkeypatch, **overrides):
    env = {
        "APP_ENV": "demo",
        "PUBLIC_DEMO": "true",
        "DEMO_QUICK_LOGIN_ENABLED": "false",
        "API_DOCS_ENABLED": "false",
        "SESSION_SECRET": STRONG_SECRET,
        "DEMO_PATIENT_PASSWORD": STRONG_PATIENT_PWD,
        "DEMO_DOCTOR_PASSWORD": STRONG_DOCTOR_PWD,
        "CORS_ALLOW_ORIGINS": "http://localhost:8081",
        "MYDOC_API_TOKEN": "",  # never reach the real MIS from tests
        "MYDOC_MODE": "synthetic",
        "DEMO_PATIENT_ID": "",
        "DEMO_DOCTOR_ID": "",
    }
    env.update(overrides)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    get_settings.cache_clear()


def test_health_exposes_no_configuration():
    body = TestClient(create_app()).get("/health").json()
    assert body == {"status": "ok", "service": "mydoc-connected-care-bff"}


def test_public_demo_valid_config_starts_and_blocks_quick_login(monkeypatch):
    _public_env(monkeypatch)
    c = TestClient(create_app())
    assert c.get("/health").status_code == 200
    assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404
    r = c.post("/api/v1/auth/demo-login", json={"role": "doctor", "phone": "+77015551234", "quick_demo": True})
    assert r.status_code == 401 and "session_token" not in r.text
    r = c.post("/api/v1/auth/demo-login", json={"role": "doctor", "phone": "+77015551234", "password": "demo-doctor-pass"})
    assert r.status_code == 401
    r = c.post("/api/v1/auth/demo-login",
               json={"role": "doctor", "phone": "+77015551234", "password": STRONG_DOCTOR_PWD})
    assert r.status_code == 200 and r.json()["session_token"].startswith("mdc1.")


@pytest.mark.parametrize(
    "override",
    [
        {"API_DOCS_ENABLED": "true"},
        {"DEMO_DOCTOR_PASSWORD": "demo-doctor-pass"},
        {"DEMO_PATIENT_PASSWORD": "demo-patient-pass"},
        {"DEMO_PATIENT_PASSWORD": "short"},
        {"SESSION_SECRET": ""},
        {"CORS_ALLOW_ORIGINS": "*"},
        {"MYDOC_MODE": "live"},
        {"MYDOC_API_TOKEN": "some-real-looking-token-value"},
        {"DEMO_PATIENT_ID": "169"},
        {"LOCAL_STORAGE_DIR": "./data"},
    ],
)
def test_public_demo_refuses_unsafe_config(monkeypatch, override):
    _public_env(monkeypatch, **override)
    with pytest.raises(RuntimeError, match="PUBLIC_DEMO"):
        create_app()


def test_lockout_uses_forwarded_client_ip_per_client(monkeypatch):
    """Behind the tunnel every TCP peer is 127.0.0.1: lockout must still be per (client, phone)."""
    _public_env(monkeypatch, LOGIN_MAX_FAILURES="2")
    c = TestClient(create_app())
    bad = {"role": "doctor", "phone": "+77015551234", "password": "wrong-password-x"}
    for _ in range(2):
        assert c.post("/api/v1/auth/demo-login", json=bad).status_code == 401
    assert c.post("/api/v1/auth/demo-login", json=bad).status_code == 429


def test_clean_install_creates_empty_db(tmp_path, monkeypatch):
    data_dir = tmp_path / "fresh" / "data"
    monkeypatch.setenv("LOCAL_STORAGE_DIR", str(data_dir))
    monkeypatch.setenv("MYDOC_API_TOKEN", "")
    get_settings.cache_clear()
    assert not data_dir.exists()
    c = TestClient(create_app())
    login = c.post("/api/v1/auth/demo-login",
                   json={"role": "doctor", "phone": "+77015551234", "quick_demo": True})
    assert login.status_code == 200
    token = login.json()["session_token"]
    assert c.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    db = data_dir / "mydoc_local.db"
    assert db.exists()
    con = sqlite3.connect(db)
    tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
    assert {"smart_visits", "local_protocols", "revoked_tokens"} <= tables
    assert con.execute("select count(*) from smart_visits").fetchone()[0] == 0
    assert con.execute("select count(*) from local_protocols").fetchone()[0] == 0
    con.close()


# --- Public demo data isolation: synthetic MyDoc, no network, no real patients -----------------

def _no_network(monkeypatch):
    import httpx

    async def _blocked(*_a, **_kw):
        raise AssertionError("network access to MyDoc attempted in synthetic mode")

    monkeypatch.setattr(httpx.AsyncClient, "send", _blocked)


def _login(c, role, phone, pwd):
    r = c.post("/api/v1/auth/demo-login", json={"role": role, "phone": phone, "password": pwd})
    assert r.status_code == 200, r.text
    return r.json(), {"Authorization": f"Bearer {r.json()['session_token']}"}


def test_synthetic_public_demo_full_booking_flow_without_network(monkeypatch):
    _public_env(monkeypatch)
    _no_network(monkeypatch)
    c = TestClient(create_app())

    pat, ph = _login(c, "patient", "+77777888888", STRONG_PATIENT_PWD)
    assert pat["patient_id"] == 900001 and sorted(pat["allowed_branch_ids"]) == [2, 19]
    assert "(DEMO)" in pat["display_name"]
    branches = c.get("/api/v1/branches", headers=ph).json()["data"]
    assert {b["id"] for b in branches} == {2, 19}

    services = c.get("/api/v1/booking/services", params={"branch_id": 2}, headers=ph).json()["data"]["services"]
    svc = next(s for s in services if s["name"] == "УЗИ почек")
    staff = c.get("/api/v1/booking/staff", params={"branch_id": 2, "service_ids": str(svc["id"])}, headers=ph).json()["data"]
    assert staff and all("(DEMO)" in s["fullname"] for s in staff)
    av = c.get("/api/v1/booking/availability",
               params={"branch_id": 2, "service_ids": str(svc["id"]), "staff_id": staff[0]["id"],
                       "datetime": svc["first_date"]}, headers=ph).json()["data"]
    day = av["date"]
    if not av["slots"]:  # late evening: take the next available date
        day = av["available_dates"][1]
        av = c.get("/api/v1/booking/availability", params={"branch_id": 2, "service_ids": str(svc["id"]),
                   "staff_id": staff[0]["id"], "datetime": day}, headers=ph).json()["data"]
    slot = av["slots"][0]["from_time"]

    body = {"branch_id": 2, "master_id": staff[0]["id"], "service_ids": str(svc["id"]), "day": day,
            "time_from": slot, "country_id": 1, "source": 1}
    hdr = {**ph, "Idempotency-Key": "synthetic-test-key-1"}
    r1 = c.post("/api/v1/appointments", json=body, headers=hdr)
    assert r1.status_code == 200, r1.text
    appt = r1.json()["data"]
    assert appt["id"] >= 700001 and "token" not in appt
    r2 = c.post("/api/v1/appointments", json=body, headers=hdr)
    assert r2.json().get("idempotent_replay") is True and r2.json()["data"]["id"] == appt["id"]
    # the same slot is now taken
    r3 = c.post("/api/v1/appointments", json=body, headers={**ph, "Idempotency-Key": "synthetic-test-key-2"})
    assert r3.status_code == 409

    journal = c.get("/api/v1/journal", params={"branch_id": 2}, headers=ph).json()["data"]
    assert any(j["id"] == appt["id"] for j in journal)
    assert all(j["patient_id"] == 900001 for j in journal)  # patient sees only own records
    other = c.get("/api/v1/journal", params={"branch_id": 2, "patient_id": 900002}, headers=ph)
    assert other.status_code == 403

    doc, dh = _login(c, "doctor", "+77015551234", STRONG_DOCTOR_PWD)
    sched = c.get("/api/v1/doctor/schedule", params={"branch_id": 2, "day": day}, headers=dh).json()["data"]
    assert any(a["id"] == appt["id"] for a in sched["appointments"])
    patients = c.get("/api/v1/patients", params={"branch_id": 2, "fio": "а"}, headers=dh).json()["data"]
    assert patients and all("(DEMO)" in p["fio"] for p in patients)
    assert all(p["iin_masked"] in (None, "000000******") for p in patients)
    # branch isolation: branch 19 schedule never contains branch 2 bookings
    s19 = c.get("/api/v1/doctor/schedule", params={"branch_id": 19, "day": day}, headers=dh).json()["data"]
    assert all(a["branch_id"] == 19 for a in s19["appointments"])
    # patient cannot use doctor-only endpoints
    assert c.get("/api/v1/patients", params={"branch_id": 2}, headers=ph).status_code == 403


def test_synthetic_mode_never_builds_real_client(monkeypatch):
    _public_env(monkeypatch)
    from app.integrations import mydoc_client
    from app.integrations.synthetic_mydoc import SyntheticMyDocClient

    def _boom(*_a, **_kw):
        raise AssertionError("real MyDocClient constructed in synthetic mode")

    monkeypatch.setattr(mydoc_client.MyDocClient, "__init__", _boom)
    assert isinstance(mydoc_client.get_mydoc_client(), SyntheticMyDocClient)


def test_synthetic_demo_records_only_for_synthetic_patient(monkeypatch):
    _public_env(monkeypatch)
    c = TestClient(create_app())
    _pat, ph = _login(c, "patient", "+77777888888", STRONG_PATIENT_PWD)
    labs = c.get("/api/v1/records/lab-results", params={"branch_id": 2}, headers=ph)
    assert labs.status_code == 200 and labs.json()["data"], labs.text
    _doc, dh = _login(c, "doctor", "+77015551234", STRONG_DOCTOR_PWD)
    other = c.get("/api/v1/records/lab-results", params={"branch_id": 2, "patient_id": 900002}, headers=dh)
    assert other.status_code == 200 and other.json()["data"] == []


def test_live_writes_disabled_by_default_nothing_is_sent(monkeypatch):
    """Real MyDoc client: POST/PATCH/DELETE are refused before any network I/O unless enabled."""
    import asyncio

    import httpx

    from app.core.config import Settings
    from app.core.exceptions import AppError
    from app.integrations.mydoc_client import MyDocClient

    monkeypatch.delenv("MYDOC_LIVE_WRITES_ENABLED", raising=False)
    sent = []

    def handler(request):
        sent.append(request.method)
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    s = Settings(_env_file=None, mydoc_api_token="t" * 40)
    assert s.mydoc_live_writes_enabled is False
    client = MyDocClient(settings=s, transport=httpx.MockTransport(handler))
    for call in (lambda: client.post("appointments", {"x": 1}),
                 lambda: client.patch("appointments/1", {"x": 1}),
                 lambda: client.delete("appointments/1"),
                 lambda: client.post("patients", {"x": 1})):
        with pytest.raises(AppError) as exc:
            asyncio.run(call())
        assert exc.value.code == "LIVE_WRITES_DISABLED"
    assert sent == []  # nothing reached the (mock) MyDoc
    asyncio.run(client.get("branches"))  # reads still work
    assert sent == ["GET"]


def test_public_demo_quick_login_allowed_only_with_synthetic_data(monkeypatch):
    """Jury convenience: password-less login in PUBLIC_DEMO works and can only reach synthetic data."""
    _public_env(monkeypatch, DEMO_QUICK_LOGIN_ENABLED="true")
    c = TestClient(create_app())
    for role, phone in (("patient", "+77777888888"), ("doctor", "+77015551234")):
        r = c.post("/api/v1/auth/demo-login", json={"role": role, "phone": phone, "quick_demo": True})
        assert r.status_code == 200, r.text
        h = {"Authorization": f"Bearer {r.json()['session_token']}"}
        branches = c.get("/api/v1/branches", headers=h).json()["data"]
        assert branches and all("DEMO" in b["short_name"] for b in branches)
    # unknown phone is still refused; docs still closed
    r = c.post("/api/v1/auth/demo-login", json={"role": "doctor", "phone": "+77000000000", "quick_demo": True})
    assert r.status_code == 401
    assert c.get("/docs").status_code == 404
    # the same flag with real MyDoc behind a public URL still refuses to start
    _public_env(monkeypatch, DEMO_QUICK_LOGIN_ENABLED="true", MYDOC_MODE="live")
    with pytest.raises(RuntimeError, match="PUBLIC_DEMO"):
        create_app()
