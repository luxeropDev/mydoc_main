from typing import Any, Optional
from fastapi import APIRouter, Depends, Query

from app.core.exceptions import AppError, MyDocBusinessError, MyDocNotFoundError
from app.core.security import (
    SessionContext,
    assert_branch_access,
    assert_patient_access,
    get_current_session,
    require_role,
)
from app.integrations.mydoc_client import MyDocClient, get_mydoc_client
from app.schemas.booking import (
    CreateAppointmentRequest,
    CreatePatientRequest,
    RescheduleAppointmentRequest,
)
from app.utils.privacy import mask_iin, mask_phone
from app.utils.time_utils import ts_to_almaty_date, ts_to_almaty_datetime, ts_to_almaty_time

router = APIRouter(tags=["MyDoc API Proxy"])

JOURNAL_STATUS_LABELS: dict[int, str] = {
    1: "Ожидание",
    2: "Пришёл",
    3: "Не пришёл",
    4: "Подтвердил",
    5: "Есть предоплата",
}


def _normalize_journal_item(
    item: dict[str, Any],
    *,
    service_map: Optional[dict[int, str]] = None,
    user_map: Optional[dict[int, str]] = None,
) -> dict[str, Any]:
    raw_status = item.get("status")
    status_int = int(raw_status) if raw_status is not None and str(raw_status).isdigit() else 1
    reg_from = item.get("reg_from") if "reg_from" in item else item.get("reg_from ")

    details = item.get("details") if isinstance(item.get("details"), list) else []
    enriched_details = []
    for d in details:
        if not isinstance(d, dict):
            continue
        sid = d.get("service_id")
        sname = service_map.get(int(sid)) if (service_map and sid is not None) else None
        enriched_details.append({**d, "service_name": sname})

    master_id = item.get("master_id")
    doctor_name = user_map.get(int(master_id)) if (user_map and master_id is not None) else None

    return {
        "id": item.get("id"),
        "patient_id": item.get("patient_id"),
        "branch_id": item.get("branch_id"),
        "master_id": master_id,
        "doctor_name": doctor_name,
        "day": ts_to_almaty_date(item.get("day")),
        "day_ts": item.get("day"),
        "time_from": ts_to_almaty_time(item.get("timefrom")),
        "time_to": ts_to_almaty_time(item.get("timeto")),
        "dateadd": ts_to_almaty_datetime(item.get("dateadd")),
        "status": status_int,
        "status_label": JOURNAL_STATUS_LABELS.get(status_int, f"Статус {status_int}"),
        "rec_status": item.get("rec_status", 1),
        "send_notice": item.get("send_notice", 0),
        "comment": item.get("comment"),
        "reg_from": reg_from,
        "last_update_time": item.get("last_update_time"),
        "details": enriched_details,
        "source_system": "mydoc",
    }


def _sanitize_patient(item: dict[str, Any]) -> dict[str, Any]:
    masked_phone = mask_phone(item.get("phone"))
    return {
        "id": item.get("id"),
        "branch_id": item.get("branch_id"),
        "fio": item.get("fio") or "Без имени",
        "dob": item.get("dob"),
        "sex": item.get("sex"),
        "phone": masked_phone,
        "phone_masked": masked_phone,
        "iin_masked": mask_iin(item.get("iin")),
        "resident": item.get("resident"),
        "online_access": item.get("online_access", 1),
        "send_notice": item.get("send_notice", 1),
        "last_update_time": item.get("last_update_time"),
        "source_system": "mydoc",
    }


async def _load_branch_maps(
    client: MyDocClient, branch_id: Optional[int]
) -> tuple[dict[int, str], dict[int, str]]:
    service_map: dict[int, str] = {}
    user_map: dict[int, str] = {}
    if not branch_id:
        return service_map, user_map
    try:
        svc_env = await client.get(
            "services",
            {"branch_id": branch_id, "limit": 100},
            use_cache=True,
            cache_ttl_sec=600,
        )
        if isinstance(svc_env.data, list):
            for s in svc_env.data:
                if isinstance(s, dict) and s.get("id"):
                    service_map[int(s["id"])] = str(s.get("name") or "")
    except Exception:
        pass
    try:
        # NOTE: MyDoc API v1.1 GET /users uses 'branche_id' (with 'e'), not 'branch_id'
        usr_env = await client.get(
            "users",
            {"branche_id": branch_id, "limit": 100},
            use_cache=True,
            cache_ttl_sec=600,
        )
        if isinstance(usr_env.data, list):
            for u in usr_env.data:
                if isinstance(u, dict) and u.get("id"):
                    user_map[int(u["id"])] = str(u.get("fullname") or u.get("username") or "")
    except Exception:
        pass
    return service_map, user_map


def _sanitize_review(item: dict[str, Any], role: str) -> dict[str, Any]:
    """Removes personal patient identifiers from public/clinic review items."""
    blocked_keys = {
        "phone",
        "cl_phone",
        "patient_phone",
        "iin",
        "cl_iin",
        "patient_iin",
        "dob",
        "cl_dob",
        "passport",
        "cl_passport",
        "email",
        "address",
        "rec_address",
    }
    if role == "patient":
        blocked_keys.update({"patient_id", "patient_fio", "client_fio", "fio"})
    return {k: v for k, v in item.items() if k.lower() not in blocked_keys}


def _filter_allowed_branches(items: list[Any], allowed_branch_ids: list[int]) -> list[dict[str, Any]]:
    allowed = set(allowed_branch_ids)
    result: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        item_branch = item.get("branch_id")
        if item_branch is not None and int(item_branch) not in allowed:
            continue
        result.append(item)
    return result


@router.get("/branches")
async def list_branches(
    name: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, None)
    env = await client.get("branches", {"name": name, "page": page, "limit": limit}, use_cache=True)
    items = env.data if isinstance(env.data, list) else []
    allowed = set(session.allowed_branch_ids)
    items = [b for b in items if isinstance(b, dict) and b.get("id") in allowed]
    return {"data": items, "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/branches/{branch_id}")
async def get_branch(
    branch_id: int,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(f"branches/{branch_id}", use_cache=True)
    return {"data": env.data, "source_system": "mydoc"}


@router.get("/meta/countries")
async def list_countries(
    code: Optional[str] = None,
    _session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    env = await client.get("countries", {"code": code, "limit": 100}, use_cache=True, cache_ttl_sec=600)
    return {"data": env.data or [], "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/meta/patient-sources")
async def list_patient_sources(
    _session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    env = await client.get("patientsources", {"limit": 100}, use_cache=True, cache_ttl_sec=300)
    return {"data": env.data or [], "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/service-categories")
async def list_service_categories(
    branch_id: Optional[int] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=100, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "servicecategories",
        {"branch_id": branch_id, "page": page, "limit": limit},
        use_cache=True,
    )
    items = _filter_allowed_branches(env.data if isinstance(env.data, list) else [], session.allowed_branch_ids)
    return {"data": items, "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/services")
async def list_services(
    branch_id: Optional[int] = None,
    cat_id: Optional[int] = None,
    name: Optional[str] = None,
    status: int = Query(default=1),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=100, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "services",
        {
            "branch_id": branch_id,
            "cat_id": cat_id,
            "name": name,
            "status": status,
            "page": page,
            "limit": limit,
        },
        use_cache=True,
    )
    items = _filter_allowed_branches(env.data if isinstance(env.data, list) else [], session.allowed_branch_ids)
    return {"data": items, "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/booking/services")
async def get_booking_services(
    branch_id: int = Query(..., gt=0),
    service_ids: Optional[str] = None,
    staff_id: Optional[int] = None,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "bookingservices",
        {"branch_id": branch_id, "service_ids": service_ids, "staff_id": staff_id},
        use_cache=True,
        cache_ttl_sec=60,
    )
    data = env.data if isinstance(env.data, dict) else {"categories": [], "services": []}
    return {
        "data": {
            "categories": data.get("categories") or [],
            "services": data.get("services") or [],
        },
        "source_system": "mydoc",
    }


@router.get("/booking/staff")
async def get_booking_staff(
    branch_id: int = Query(..., gt=0),
    service_ids: Optional[str] = None,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "bookingstaff",
        {"branch_id": branch_id, "service_ids": service_ids},
        use_cache=True,
        cache_ttl_sec=60,
    )
    return {"data": env.data if isinstance(env.data, list) else [], "source_system": "mydoc"}


@router.get("/booking/availability")
async def get_booking_availability(
    branch_id: int = Query(..., gt=0),
    service_ids: str = Query(..., min_length=1),
    staff_id: int = Query(..., gt=0),
    datetime: Optional[str] = None,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "bookingavailability",
        {
            "branch_id": branch_id,
            "service_ids": service_ids,
            "staff_id": staff_id,
            "datetime": datetime,
        },
        use_cache=False,
    )
    return {"data": env.data, "source_system": "mydoc"}


@router.post("/appointments")
async def create_appointment(
    body: CreateAppointmentRequest,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, body.branch_id, require_branch=True)
    if session.role == "patient":
        if body.has_scenario_b_fields:
            raise AppError(
                "Пациент может оформлять запись только на собственный привязанный профиль. Передача персональных данных другого лица запрещена.",
                status_code=403,
                code="FORBIDDEN_PATIENT_DATA",
            )
        effective_patient_id = assert_patient_access(session, body.cl_id)
        body = body.model_copy(update={"cl_id": effective_patient_id})
    else:
        if body.cl_id is None and not body.has_scenario_b_fields:
            raise AppError(
                "Укажите идентификатор пациента (cl_id) или заполните обязательные данные нового пациента.",
                status_code=422,
                code="VALIDATION_ERROR",
            )
    payload = body.to_mydoc_payload()
    env = await client.post("appointments", json_body=payload)
    client.invalidate_cache("bookingservices")
    return {"data": env.data, "source_system": "mydoc"}


async def _assert_patient_owns_appointment(
    session: SessionContext,
    client: MyDocClient,
    appointment_id: int,
    branch_id: Optional[int],
) -> None:
    """For patient sessions, verifies that appointment_id belongs to session.patient_id."""
    if session.role == "doctor":
        return
    effective_patient_id = assert_patient_access(session, None)
    journal_env = await client.get(
        "journal",
        {
            "branch_id": branch_id,
            "patient_id": effective_patient_id,
            "rec_status": 1,
        },
        use_cache=False,
    )
    items = journal_env.data if isinstance(journal_env.data, list) else []
    allowed_branches = set(session.allowed_branch_ids)
    owns = any(
        isinstance(item, dict)
        and item.get("id") == appointment_id
        and item.get("patient_id") == effective_patient_id
        and (item.get("branch_id") is None or int(item["branch_id"]) in allowed_branches)
        for item in items
    )
    if not owns:
        raise AppError(
            "Запись не найдена среди ваших записей или доступ к ней запрещён.",
            status_code=403,
            code="FORBIDDEN_PATIENT_DATA",
        )


@router.delete("/appointments/{appointment_id}")
async def cancel_appointment(
    appointment_id: int,
    branch_id: Optional[int] = None,
    calling_res: Optional[int] = None,
    comment: Optional[str] = Query(default=None, max_length=255),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id, require_branch=True)
    await _assert_patient_owns_appointment(session, client, appointment_id, branch_id)
    env = await client.delete(
        f"appointments/{appointment_id}",
        params={"branch_id": branch_id, "calling_res": calling_res, "comment": comment},
    )
    client.invalidate_cache("bookingservices")
    return {"data": env.data, "source_system": "mydoc"}


@router.patch("/appointments/{appointment_id}")
async def reschedule_appointment(
    appointment_id: int,
    body: RescheduleAppointmentRequest,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, body.branch_id, require_branch=True)
    await _assert_patient_owns_appointment(session, client, appointment_id, body.branch_id)

    # Verify slot availability if branch_id is provided before sending PATCH
    if body.branch_id is not None:
        avail_env = await client.get(
            "bookingavailability",
            {
                "branch_id": body.branch_id,
                "service_ids": body.service_ids,
                "staff_id": body.master_id,
                "datetime": body.day,
            },
            use_cache=False,
        )
        avail_data = avail_env.data if isinstance(avail_env.data, dict) else {}
        slots = avail_data.get("slots") if isinstance(avail_data.get("slots"), list) else []
        available_times = {
            str(s.get("from_time", "")).strip()
            for s in slots
            if isinstance(s, dict) and s.get("from_time")
        }
        if available_times and body.time_from not in available_times:
            raise AppError(
                "Выбранное время уже занято или недоступно. Выберите другой свободный слот.",
                status_code=409,
                code="SLOT_ALREADY_TAKEN",
            )

    env = await client.patch(f"appointments/{appointment_id}", json_body=body.to_mydoc_payload())
    client.invalidate_cache("bookingservices")
    return {"data": env.data, "source_system": "mydoc"}


@router.get("/journal")
async def list_journal(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    master_id: Optional[int] = None,
    status: Optional[int] = None,
    rec_status: int = Query(default=1),
    day: Optional[str] = None,
    cursor: Optional[str] = None,
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    env = await client.get(
        "journal",
        {
            "branch_id": branch_id,
            "patient_id": effective_patient_id,
            "master_id": master_id,
            "status": status,
            "rec_status": rec_status,
            "day": day,
            "cursor": cursor,
        },
        use_cache=False,
    )
    raw_items = _filter_allowed_branches(
        env.data if isinstance(env.data, list) else [],
        session.allowed_branch_ids,
    )
    if session.role == "patient":
        raw_items = [
            item for item in raw_items
            if item.get("patient_id") == effective_patient_id
        ]
    service_map, user_map = await _load_branch_maps(client, branch_id) if raw_items else ({}, {})
    normalized = [
        _normalize_journal_item(item, service_map=service_map, user_map=user_map)
        for item in raw_items
        if isinstance(item, dict)
    ]
    return {"data": normalized, "pagination": env.pagination, "source_system": "mydoc"}


@router.get("/patients")
async def list_patients(
    branch_id: Optional[int] = None,
    id: Optional[int] = None,
    fio: Optional[str] = None,
    phone: Optional[str] = None,
    iin: Optional[str] = None,
    cursor: Optional[str] = None,
    limit: int = Query(default=30, ge=1, le=100),
    session: SessionContext = Depends(require_role("doctor")),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    env = await client.get(
        "patients",
        {
            "branch_id": branch_id,
            "id": id,
            "fio": fio,
            "phone": phone,
            "iin": iin,
            "cursor": cursor,
            "limit": limit,
        },
        use_cache=False,
    )
    raw_items = _filter_allowed_branches(
        env.data if isinstance(env.data, list) else [],
        session.allowed_branch_ids,
    )
    sanitized = [_sanitize_patient(p) for p in raw_items]
    return {"data": sanitized, "pagination": env.pagination, "source_system": "mydoc"}


@router.post("/patients")
async def create_patient(
    body: CreatePatientRequest,
    session: SessionContext = Depends(require_role("doctor")),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, body.branch_id)
    env = await client.post("patients", json_body=body.model_dump(exclude_none=True))
    return {"data": env.data, "source_system": "mydoc"}


@router.get("/patient-seeing")
async def list_patient_seeing(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    user_id: Optional[int] = None,
    cursor: Optional[str] = None,
    limit: int = Query(default=30, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    """Strictly passes status=1 per organizer instruction. Gracefully handles 404 if disabled on test subscriber."""
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    try:
        env = await client.get(
            "patient-seeing",
            {
                "branch_id": branch_id,
                "patient_id": effective_patient_id,
                "user_id": user_id,
                "status": 1,
                "cursor": cursor,
                "limit": limit,
            },
            use_cache=False,
        )
    except (MyDocNotFoundError, MyDocBusinessError) as exc:
        if isinstance(exc, MyDocBusinessError) and exc.status_code != 404:
            raise
        return {
            "data": [],
            "pagination": None,
            "source_system": "mydoc",
            "api_available": False,
            "notice": exc.message,
        }

    raw_items = _filter_allowed_branches(
        env.data if isinstance(env.data, list) else [],
        session.allowed_branch_ids,
    )
    if session.role == "patient":
        raw_items = [
            item for item in raw_items
            if item.get("patient_id") == effective_patient_id
        ]
    normalized = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if int(item.get("status", 0)) != 1:
            continue
        normalized.append(
            {
                "id": item.get("id"),
                "patient_id": item.get("patient_id"),
                "user_id": item.get("user_id"),
                "branch_id": item.get("branch_id"),
                "status": 1,
                "create_date": ts_to_almaty_datetime(item.get("create_date")),
                "last_update_time": item.get("last_update_time"),
                "details": item.get("details") if isinstance(item.get("details"), list) else [],
                "source_system": "mydoc",
            }
        )
    return {
        "data": normalized,
        "pagination": env.pagination,
        "source_system": "mydoc",
        "api_available": True,
    }


@router.get("/doctor/staff")
async def list_doctor_staff(
    branch_id: int = Query(..., gt=0),
    session: SessionContext = Depends(require_role("doctor")),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    users_env = await client.get("users", {"branche_id": branch_id, "limit": 100}, use_cache=True, cache_ttl_sec=600)
    pos_env = await client.get("positions", {"branch_id": branch_id, "limit": 100}, use_cache=True)
    up_env = await client.get("userpositions", {"branch_id": branch_id, "limit": 100}, use_cache=True)

    positions_map: dict[str, str] = {}
    for p in (pos_env.data or []):
        if isinstance(p, dict) and p.get("id") is not None:
            positions_map[str(p["id"])] = str(p.get("name") or "")

    user_pos_map: dict[int, list[str]] = {}
    for up in (up_env.data or []):
        if isinstance(up, dict) and up.get("user_id") is not None:
            uid = int(up["user_id"])
            pname = positions_map.get(str(up.get("pos_id")))
            if pname:
                user_pos_map.setdefault(uid, []).append(pname)

    staff = []
    for u in (users_env.data or []):
        if not isinstance(u, dict) or not u.get("id"):
            continue
        uid = int(u["id"])
        staff.append(
            {
                "id": uid,
                "fullname": u.get("fullname") or u.get("username") or f"Врач #{uid}",
                "username": mask_phone(u.get("username")),
                "positions": user_pos_map.get(uid, []),
                "branch_id": branch_id,
            }
        )

    return {"data": staff, "source_system": "mydoc"}


@router.get("/doctor/schedule")
async def get_doctor_schedule(
    branch_id: int = Query(..., gt=0),
    master_id: Optional[int] = None,
    day: Optional[str] = None,
    session: SessionContext = Depends(require_role("doctor")),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    journal_env = await client.get(
        "journal",
        {
            "branch_id": branch_id,
            "master_id": master_id,
            "day": day,
            "rec_status": 1,
        },
        use_cache=False,
    )
    worktime_items: list[dict[str, Any]] = []
    try:
        wt_env = await client.get(
            "worktime",
            {"branch_id": branch_id, "user_id": master_id, "limit": 50},
            use_cache=True,
            cache_ttl_sec=120,
        )
        for wt in (wt_env.data or []):
            if not isinstance(wt, dict):
                continue
            worktime_items.append(
                {
                    "id": wt.get("id"),
                    "branch_id": wt.get("branch_id"),
                    "user_id": wt.get("user_id"),
                    "doc_id": wt.get("doc_id"),
                    "day": ts_to_almaty_date(wt.get("day")),
                    "time_from": ts_to_almaty_time(wt.get("time_from")),
                    "time_to": ts_to_almaty_time(wt.get("time_to")),
                    "is_staff": wt.get("is_staff"),
                }
            )
    except Exception:
        worktime_items = []

    raw_appointments = [item for item in (journal_env.data or []) if isinstance(item, dict)]
    # Skip 2 catalog requests (services + users) when schedule has no appointments
    service_map, user_map = await _load_branch_maps(client, branch_id) if raw_appointments else ({}, {})
    appointments = [
        _normalize_journal_item(item, service_map=service_map, user_map=user_map)
        for item in raw_appointments
    ]

    return {
        "data": {
            "appointments": appointments,
            "worktime": worktime_items,
        },
        "source_system": "mydoc",
    }


@router.get("/payments/checks")
async def list_payment_checks(
    branch_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    """Read-only payment checks from MyDoc (Kaspi/WebKassa integration info only)."""
    assert_branch_access(session, branch_id)
    effective_patient_id = assert_patient_access(session, patient_id)
    try:
        env = await client.get(
            "paymentchecks",
            {
                "branch_id": branch_id,
                "patient_id": effective_patient_id,
                "status": 1,
                "page": page,
                "limit": limit,
            },
            use_cache=False,
        )
        items = _filter_allowed_branches(
            env.data if isinstance(env.data, list) else [],
            session.allowed_branch_ids,
        )
        if session.role == "patient":
            items = [
                chk for chk in items
                if chk.get("patient_id") == effective_patient_id
            ]
    except MyDocNotFoundError:
        items = []
    return {
        "data": items,
        "source_system": "mydoc",
        "integrations_notice": "Оплата проводится через действующие интеграции MyDoc (Kaspi / WebKassa). Онлайн-списание в мобильном приложении не имитируется.",
    }


@router.get("/reviews")
async def list_reviews(
    branch_id: Optional[int] = None,
    master_id: Optional[int] = None,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    try:
        env = await client.get(
            "reviews",
            {"branch_id": branch_id, "master_id": master_id, "page": page, "limit": limit},
            use_cache=True,
            cache_ttl_sec=120,
        )
        raw_items = _filter_allowed_branches(
            env.data if isinstance(env.data, list) else [],
            session.allowed_branch_ids,
        )
        items = [_sanitize_review(rev, session.role) for rev in raw_items]
    except MyDocNotFoundError:
        items = []
    return {"data": items, "source_system": "mydoc"}


@router.get("/reviews/summary")
async def get_reviews_summary(
    branch_id: int = Query(..., gt=0),
    session: SessionContext = Depends(get_current_session),
    client: MyDocClient = Depends(get_mydoc_client),
) -> dict:
    assert_branch_access(session, branch_id)
    try:
        env = await client.get(
            "compilereviews",
            {"branch_id": branch_id},
            use_cache=True,
            cache_ttl_sec=120,
        )
        data = env.data if isinstance(env.data, list) else (env.data or [])
    except MyDocNotFoundError:
        data = []
    return {"data": data, "source_system": "mydoc"}
