import time
from pathlib import Path
import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.security import SessionContext, issue_session_token
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.main import create_app
from app.schemas.protocol import ProtocolCreateRequest, ProtocolFields
from app.schemas.smart_visit import SmartVisitAnswers, SmartVisitCreateRequest
from app.services.protocol_service import ProtocolService, get_protocol_service
from app.services.smart_visit_service import SmartVisitService, get_smart_visit_service


def _make_token(
    role: str,
    *,
    patient_id: int | None = None,
    doctor_id: int | None = None,
    branches: list[int] | None = None,
) -> str:
    ctx = SessionContext(
        role=role,  # type: ignore[arg-type]
        display_name="Test User",
        phone_masked="+7 (777) ***-**-88",
        patient_id=patient_id,
        doctor_id=doctor_id,
        allowed_branch_ids=branches if branches is not None else [2],
        exp=int(time.time()) + 3600,
    )
    return issue_session_token(ctx)


def _mock_mydoc_client() -> MyDocClient:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.rstrip("/")
        if path.endswith("/journal"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [
                        {"id": 10, "patient_id": 101, "branch_id": 2, "master_id": 5, "day": 1797292800, "timefrom": 1797328800, "timeto": 1797330600, "status": 1, "rec_status": 1, "details": []},
                        {"id": 11, "patient_id": 202, "branch_id": 2, "master_id": 5, "day": 1797292800, "timefrom": 1797332400, "timeto": 1797334200, "status": 1, "rec_status": 1, "details": []},
                    ],
                    "Pagination": None,
                },
            )
        if path.endswith("/paymentchecks"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [
                        {"id": 1, "patient_id": 101, "number": "CHK-101", "money": 5000, "type": 1, "time": 1797292800, "status": 1, "branch_id": 2},
                        {"id": 2, "patient_id": 202, "number": "CHK-202", "money": 9000, "type": 1, "time": 1797292800, "status": 1, "branch_id": 2},
                    ],
                    "Pagination": None,
                },
            )
        if path.endswith("/patient-seeing"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [
                        {"id": 1, "patient_id": 101, "user_id": 5, "branch_id": 2, "status": 1, "details": []},
                        {"id": 2, "patient_id": 202, "user_id": 5, "branch_id": 2, "status": 1, "details": []},
                    ],
                    "Pagination": None,
                },
            )
        if path.endswith("/patients"):
            return httpx.Response(
                200,
                json={
                    "IsSuccess": True,
                    "Error": None,
                    "Data": [{"id": 101, "branch_id": 2, "fio": "Пациент 101", "phone": "77771112233", "iin": "920515300123", "online_access": 1}],
                    "Pagination": None,
                },
            )
        if path.endswith("/services") or path.endswith("/users"):
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})
        if "/appointments/" in path:
            return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": {"id": 10, "status": 0}, "Pagination": None})
        return httpx.Response(200, json={"IsSuccess": True, "Error": None, "Data": [], "Pagination": None})

    settings = Settings(mydoc_api_token="test-token-123", mydoc_rate_limit_interval_sec=0.0)
    return MyDocClient(settings=settings, transport=httpx.MockTransport(handler))


def _build_isolated_app(tmp_path: Path):
    app = create_app()
    mock_client = _mock_mydoc_client()
    proto_svc = ProtocolService(storage_path=tmp_path / "protocols.json")
    sv_svc = SmartVisitService(storage_path=tmp_path / "sv.json")

    p1 = proto_svc.create_protocol(
        ProtocolCreateRequest(
            branch_id=2,
            patient_id=101,
            patient_name="Пациент 101",
            doctor_name="Врач",
            visit_date="2026-12-15",
            status="completed_local",
            fields=ProtocolFields(complaints="Свои жалобы"),
        )
    )
    p2 = proto_svc.create_protocol(
        ProtocolCreateRequest(
            branch_id=2,
            patient_id=202,
            patient_name="Чужой Пациент 202",
            doctor_name="Врач",
            visit_date="2026-12-15",
            status="completed_local",
            fields=ProtocolFields(complaints="Чужие жалобы"),
        )
    )
    sv1 = sv_svc.create_record(
        SmartVisitCreateRequest(
            branch_id=2,
            patient_id=101,
            patient_name="Пациент 101",
            answers=SmartVisitAnswers(visit_reason="Свой визит"),
        )
    )
    sv2 = sv_svc.create_record(
        SmartVisitCreateRequest(
            branch_id=2,
            patient_id=202,
            patient_name="Чужой Пациент 202",
            answers=SmartVisitAnswers(visit_reason="Чужой визит"),
        )
    )

    app.dependency_overrides[get_mydoc_client] = lambda: mock_client
    app.dependency_overrides[get_protocol_service] = lambda: proto_svc
    app.dependency_overrides[get_smart_visit_service] = lambda: sv_svc
    return app, (p1, p2, sv1, sv2)


# --- P0.1: Patient Data Isolation Tests ---

def test_patient_with_valid_id_gets_only_own_data(tmp_path: Path):
    app, (p1, p2, sv1, sv2) = _build_isolated_app(tmp_path)
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=101)}"}

    # Journal returns ONLY patient 101
    r_j = client.get("/api/v1/journal?branch_id=2", headers=headers)
    assert r_j.status_code == 200
    assert [i["patient_id"] for i in r_j.json()["data"]] == [101]

    # Payment checks returns ONLY patient 101
    r_chk = client.get("/api/v1/payments/checks?branch_id=2", headers=headers)
    assert r_chk.status_code == 200
    assert [c["number"] for c in r_chk.json()["data"]] == ["CHK-101"]

    # Protocols returns ONLY patient 101
    r_p = client.get("/api/v1/protocols?branch_id=2", headers=headers)
    assert r_p.status_code == 200
    assert [p["id"] for p in r_p.json()] == [p1.id]

    # Own protocol by ID succeeds, other patient's protocol by ID is 403
    assert client.get(f"/api/v1/protocols/{p1.id}", headers=headers).status_code == 200
    assert client.get(f"/api/v1/protocols/{p2.id}", headers=headers).status_code == 403

    # Smart visits returns ONLY patient 101
    r_sv = client.get("/api/v1/smart-visit?branch_id=2", headers=headers)
    assert r_sv.status_code == 200
    assert [s["id"] for s in r_sv.json()] == [sv1.id]

    # Own smart visit by ID succeeds, other patient's is 403
    assert client.get(f"/api/v1/smart-visit/{sv1.id}", headers=headers).status_code == 200
    assert client.get(f"/api/v1/smart-visit/{sv2.id}", headers=headers).status_code == 403

    # Patient-seeing returns ONLY patient 101
    r_ps = client.get("/api/v1/patient-seeing?branch_id=2", headers=headers)
    assert r_ps.status_code == 200
    assert [x["patient_id"] for x in r_ps.json()["data"]] == [101]


def test_patient_cannot_request_other_patient_id_anywhere(tmp_path: Path):
    app, (_p1, p2, _sv1, sv2) = _build_isolated_app(tmp_path)
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=101)}"}

    assert client.get("/api/v1/journal?branch_id=2&patient_id=202", headers=headers).status_code == 403
    assert client.get("/api/v1/payments/checks?branch_id=2&patient_id=202", headers=headers).status_code == 403
    assert client.get("/api/v1/protocols?branch_id=2&patient_id=202", headers=headers).status_code == 403
    assert client.get(f"/api/v1/protocols/{p2.id}", headers=headers).status_code == 403
    assert client.get("/api/v1/smart-visit?branch_id=2&patient_id=202", headers=headers).status_code == 403
    assert client.get(f"/api/v1/smart-visit/{sv2.id}", headers=headers).status_code == 403
    assert client.get("/api/v1/patient-seeing?branch_id=2&patient_id=202", headers=headers).status_code == 403
    assert client.get("/api/v1/patients?branch_id=2", headers=headers).status_code == 403

    # Patient cannot cancel or reschedule another patient's appointment (#11 belongs to patient 202)
    assert client.delete("/api/v1/appointments/11?branch_id=2", headers=headers).status_code == 403
    assert client.patch(
        "/api/v1/appointments/11",
        headers=headers,
        json={"day": "2026-12-20", "time_from": "11:00", "master_id": 5, "service_ids": "10", "branch_id": 2},
    ).status_code == 403


def test_patient_without_patient_id_is_strictly_blocked_from_personal_data(tmp_path: Path):
    """Critical P0.1: Even when DEMO_PATIENT_ID is empty (session.patient_id is None),
    patient MUST NOT see any other patient's data on ANY route."""
    app, (p1, p2, sv1, sv2) = _build_isolated_app(tmp_path)
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {_make_token('patient', patient_id=None)}"}

    for url in [
        "/api/v1/journal?branch_id=2",
        "/api/v1/journal?branch_id=2&patient_id=101",
        "/api/v1/payments/checks?branch_id=2",
        "/api/v1/payments/checks?branch_id=2&patient_id=101",
        "/api/v1/protocols?branch_id=2",
        f"/api/v1/protocols/{p1.id}",
        f"/api/v1/protocols/{p2.id}",
        "/api/v1/smart-visit?branch_id=2",
        f"/api/v1/smart-visit/{sv1.id}",
        f"/api/v1/smart-visit/{sv2.id}",
        "/api/v1/patient-seeing?branch_id=2",
        "/api/v1/patients?branch_id=2",
    ]:
        res = client.get(url, headers=headers)
        assert res.status_code == 403, f"Expected 403 for {url}, got {res.status_code}: {res.text}"

    # Also blocked from creating smart visit spoofing patient_id or cancelling/rescheduling appointments
    r_create_sv = client.post(
        "/api/v1/smart-visit",
        headers=headers,
        json={"branch_id": 2, "patient_id": 202, "patient_name": "Spoof", "answers": {}},
    )
    assert r_create_sv.status_code == 403
    assert client.delete("/api/v1/appointments/10?branch_id=2", headers=headers).status_code == 403
    assert client.patch(
        "/api/v1/appointments/10",
        headers=headers,
        json={"day": "2026-12-20", "time_from": "11:00", "master_id": 5, "service_ids": "10", "branch_id": 2},
    ).status_code == 403


def test_doctor_retains_intended_access(tmp_path: Path):
    app, (p1, p2, sv1, sv2) = _build_isolated_app(tmp_path)
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {_make_token('doctor', doctor_id=5)}"}

    r_pts = client.get("/api/v1/patients?branch_id=2", headers=headers)
    assert r_pts.status_code == 200
    assert len(r_pts.json()["data"]) == 1

    r_protos = client.get("/api/v1/protocols?branch_id=2", headers=headers)
    assert r_protos.status_code == 200
    assert {p["id"] for p in r_protos.json()} == {p1.id, p2.id}

    r_svs = client.get("/api/v1/smart-visit?branch_id=2", headers=headers)
    assert r_svs.status_code == 200
    assert {s["id"] for s in r_svs.json()} == {sv1.id, sv2.id}


def test_unauthenticated_requests_denied(tmp_path: Path):
    app, (p1, _p2, sv1, _sv2) = _build_isolated_app(tmp_path)
    client = TestClient(app)
    for url in [
        "/api/v1/journal?branch_id=2",
        "/api/v1/payments/checks?branch_id=2",
        "/api/v1/protocols",
        f"/api/v1/protocols/{p1.id}",
        "/api/v1/smart-visit",
        f"/api/v1/smart-visit/{sv1.id}",
        "/api/v1/patients?branch_id=2",
        "/api/v1/patient-seeing?branch_id=2",
    ]:
        assert client.get(url).status_code == 401


# --- P0.2: Strict Demo Auth Tests ---

def test_demo_auth_strict_validation(monkeypatch):
    # Independent of the developer's backend/.env (a fresh `cp .env.example .env` has other passwords).
    monkeypatch.setenv("DEMO_PATIENT_PASSWORD", "demo-patient-pass")
    monkeypatch.setenv("DEMO_DOCTOR_PASSWORD", "demo-doctor-pass")
    get_settings.cache_clear()
    app = create_app()
    app.dependency_overrides[get_mydoc_client] = _mock_mydoc_client
    client = TestClient(app)

    # 1. Valid demo patient (password)
    r_ok_pat = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77777888888", "password": "demo-patient-pass", "quick_demo": False},
    )
    assert r_ok_pat.status_code == 200
    assert r_ok_pat.json()["role"] == "patient"
    assert r_ok_pat.json()["session_token"].startswith("mdc1.")

    # 2. Valid demo doctor (password)
    r_ok_doc = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "doctor", "phone": "+77015551234", "password": "demo-doctor-pass", "quick_demo": False},
    )
    assert r_ok_doc.status_code == 200
    assert r_ok_doc.json()["role"] == "doctor"
    assert r_ok_doc.json()["session_token"].startswith("mdc1.")

    # 3. Unknown phone with arbitrary 3+ char password MUST FAIL (was previously allowed!)
    r_unknown = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77001112233", "password": "abc", "quick_demo": False},
    )
    assert r_unknown.status_code == 401
    assert "session_token" not in r_unknown.json()

    # 4. Unknown phone even with quick_demo=True MUST FAIL
    r_unknown_quick = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "doctor", "phone": "+77009998877", "quick_demo": True},
    )
    assert r_unknown_quick.status_code == 401
    assert "session_token" not in r_unknown_quick.json()

    # 5. Wrong password for valid demo account MUST FAIL
    r_wrong_pw = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77777888888", "password": "wrong-password", "quick_demo": False},
    )
    assert r_wrong_pw.status_code == 401
    assert "session_token" not in r_wrong_pw.json()

    # 6. Cross-role login: patient phone trying to log in as doctor MUST FAIL
    r_cross1 = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "doctor", "phone": "+77777888888", "password": "demo-patient-pass", "quick_demo": False},
    )
    assert r_cross1.status_code == 401
    assert "session_token" not in r_cross1.json()

    # 7. Cross-role login: doctor phone trying to log in as patient MUST FAIL
    r_cross2 = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77015551234", "quick_demo": True},
    )
    assert r_cross2.status_code == 401
    assert "session_token" not in r_cross2.json()

    # 8. Invalid role -> 422
    r_bad_role = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "admin", "phone": "+77777888888", "password": "demo-patient-pass"},
    )
    assert r_bad_role.status_code == 422

    # 9. Empty phone / empty password -> 422
    assert client.post("/api/v1/auth/demo-login", json={"role": "patient", "phone": ""}).status_code == 422
    assert client.post(
        "/api/v1/auth/demo-login",
        json={"role": "patient", "phone": "+77777888888", "password": "", "quick_demo": False},
    ).status_code == 401  # uniform failure: no account-existence oracle
