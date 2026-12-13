"""Booking flow on mock transport (NOT a live MyDoc test; see docs/QA_REPORT.md)."""
import json
import time

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.main import create_app

BODY = {"branch_id": 1, "master_id": 5, "service_ids": "10", "day": "2026-12-20",
        "time_from": "10:00", "country_id": 1, "source": 1}


def _h(patient_id=101, branches=(1,), role="patient"):
    t = issue_session_token(SessionContext(role=role, display_name="T", phone_masked="m", patient_id=patient_id if role == "patient" else None,
                                           allowed_branch_ids=list(branches), exp=int(time.time()) + 600))
    return {"Authorization": t}


def _app(handler):
    app = create_app()
    s = Settings(_env_file=None, mydoc_api_token="t", mydoc_rate_limit_interval_sec=0.0)
    app.dependency_overrides[get_mydoc_client] = lambda: MyDocClient(settings=s, transport=httpx.MockTransport(handler))
    return TestClient(app, raise_server_exceptions=False)


def _ok(data):
    return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": data, "Pagination": None})


def test_bound_patient_booking_forces_own_cl_id():
    seen = {}
    def h(req):
        if req.method == "POST":
            seen["body"] = json.loads(req.content)
        return _ok({"id": 900})
    r = _app(h).post("/api/v1/appointments", headers=_h(101), json=BODY)
    assert r.status_code == 200 and seen["body"]["cl_id"] == 101


def test_patient_foreign_cl_id_denied_without_upstream_call():
    n = {"c": 0}
    def h(req):
        n["c"] += 1
        return _ok({})
    for extra in ({"cl_id": 999}, {"cl_name": "Чужой Человек"}, {"cl_iin": "920515300123"}):
        r = _app(h).post("/api/v1/appointments", headers=_h(101), json={**BODY, **extra})
        assert r.status_code in (403, 422)
    assert n["c"] == 0


def test_unbound_patient_and_wrong_branch_denied():
    c = _app(lambda r: _ok({}))
    assert c.post("/api/v1/appointments", headers=_h(None), json=BODY).status_code == 403
    assert c.post("/api/v1/appointments", headers=_h(101, branches=(2,)), json=BODY).status_code == 403
    assert c.post("/api/v1/appointments", headers=_h(101), json={**BODY, "branch_id": -1}).status_code == 422


def test_upstream_errors_do_not_leak_and_post_not_retried():
    calls = {"n": 0}
    def timeout(req):
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=req)
    r = _app(timeout).post("/api/v1/appointments", headers=_h(101), json=BODY)
    assert r.status_code == 502 and calls["n"] == 1 and "Traceback" not in r.text

    def conflict(req):
        return httpx.Response(200, json={"IsSuccess": False, "Error": "Время занято", "Data": None, "Pagination": None})
    r = _app(conflict).post("/api/v1/appointments", headers=_h(101), json=BODY)
    assert r.status_code >= 400 and r.json()["ok"] is False
