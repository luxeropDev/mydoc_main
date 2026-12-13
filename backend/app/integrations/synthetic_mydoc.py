"""In-process SYNTHETIC MyDoc API v1.1 for the public demo (MYDOC_MODE=synthetic).

* No network, no token: this class never opens a socket, so a public demo BFF physically cannot
  reach the real MIS or any real patient card.
* Every person here is fictional and marked "(DEMO)"; IINs are all-zero placeholders.
* Same response shapes as the real API (envelope {IsSuccess, Error, Data, Pagination}), so the
  BFF routes, authorization checks and the mobile app run unchanged.
* State (bookings, new patients) lives in process memory only and resets on restart.
"""
from __future__ import annotations

import itertools
import threading
from datetime import timedelta
from typing import Any, Optional

from app.core.exceptions import MyDocNotFoundError
from app.integrations.response_parser import MyDocEnvelope, parse_mydoc_response
from app.utils.privacy import normalize_phone_digits
from app.utils.time_utils import almaty_day_start_ts, format_almaty_date, now_almaty, ts_to_almaty_date

SYNTHETIC_PATIENT_ID = 900001  # bound to DEMO_PATIENT_PHONE

_BRANCHES = [
    {"id": 2, "name": "MD", "short_name": "Первый филиал (DEMO)", "director": "Демо Директор", "bin": "000000000000"},
    {"id": 19, "name": "MD - 2", "short_name": "Второй филиал (DEMO)", "director": "Демо Директор", "bin": "000000000000"},
]
_CATEGORIES = {
    2: [{"id": 201, "name": "Консультации", "branch_id": 2}, {"id": 202, "name": "УЗИ", "branch_id": 2}],
    19: [{"id": 1901, "name": "Консультации", "branch_id": 19}, {"id": 1902, "name": "Анализы", "branch_id": 19}],
}
_SERVICES = {
    2: [
        {"id": 2101, "cat_id": 201, "name": "Консультация врача-терапевта", "cost": 9500, "duration": 1800},
        {"id": 2102, "cat_id": 202, "name": "УЗИ органов брюшной полости", "cost": 8500, "duration": 1800},
        {"id": 2103, "cat_id": 202, "name": "УЗИ почек", "cost": 8000, "duration": 1200},
    ],
    19: [
        {"id": 19101, "cat_id": 1901, "name": "Консультация врача-педиатра", "cost": 10000, "duration": 1800},
        {"id": 19102, "cat_id": 1902, "name": "Общий анализ крови", "cost": 2500, "duration": 600},
    ],
}
_STAFF = {  # id, fullname, position, service ids
    2: [
        (9001, "Сапарова Алия (DEMO)", "Врач-терапевт", {2101}),
        (9002, "Ким Артём (DEMO)", "Врач УЗД", {2102, 2103}),
    ],
    19: [
        (9101, "Омарова Дана (DEMO)", "Врач-педиатр", {19101}),
        (9102, "Лаборатория (DEMO)", "Медсестра", {19102}),
    ],
}
_PATIENTS_SEED = [
    # id, branch_id, fio, phone (synthetic, never dialled), dob, sex
    (SYNTHETIC_PATIENT_ID, 2, "Айгерим Нурланова (DEMO)", None, "01.01.1990", 2),
    (900002, 2, "Ерлан Тестов (DEMO)", "77000000002", "02.02.1985", 1),
    (900003, 2, "Мадина Примерова (DEMO)", "77000000003", "03.03.1995", 2),
    (900004, 19, "Тимур Образцов (DEMO)", "77000000004", "04.04.2015", 1),
]
_WORK_FROM, _WORK_TO = 9 * 3600, 18 * 3600


def _ok(data: Any, pagination: Optional[dict] = None) -> MyDocEnvelope:
    return parse_mydoc_response(200, {"IsSuccess": True, "Error": None, "Data": data, "Pagination": pagination})


def _fail(message: str) -> MyDocEnvelope:
    # Raises MyDocBusinessError with the same classification as real MyDoc errors.
    return parse_mydoc_response(200, {"IsSuccess": False, "Error": message, "Data": None, "Pagination": None})


def _int(v: Any) -> Optional[int]:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _csv_ids(v: Any) -> set[int]:
    return {i for i in (_int(x) for x in str(v or "").split(",")) if i}


def _hhmm(sec: int) -> str:
    return f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}"


def _sec(hhmm: str) -> Optional[int]:
    try:
        h, m = str(hhmm).strip().split(":")[:2]
        return int(h) * 3600 + int(m) * 60
    except (ValueError, TypeError):
        return None


class SyntheticMyDocClient:
    """Drop-in replacement for MyDocClient (same public methods), backed by fictional data."""

    def __init__(self, demo_patient_phone: str = "+77777888888") -> None:
        self._lock = threading.Lock()
        self._ids = itertools.count(700001)
        self._patient_ids = itertools.count(900100)
        self._patients: list[dict[str, Any]] = []
        for pid, br, fio, phone, dob, sex in _PATIENTS_SEED:
            self._patients.append({
                "id": pid, "branch_id": br, "fio": fio,
                "phone": phone or normalize_phone_digits(demo_patient_phone),
                "iin": "000000000000", "dob": dob, "sex": sex, "resident": 1,
                "online_access": 1, "send_notice": 1, "last_update_time": "2026-12-01 09:00:00",
            })
        self._journal: list[dict[str, Any]] = []
        self._seed_journal()

    # --- MyDocClient-compatible surface -------------------------------------------------
    async def close(self) -> None:
        return None

    def invalidate_cache(self, prefix: str = "") -> None:
        return None

    async def get(self, path: str, params: Optional[dict[str, Any]] = None, *, use_cache: bool = False,
                  cache_ttl_sec: Optional[int] = None) -> MyDocEnvelope:
        return await self.request("GET", path, params=params)

    async def post(self, path: str, json_body: dict[str, Any]) -> MyDocEnvelope:
        return await self.request("POST", path, json_body=json_body)

    async def delete(self, path: str, params: Optional[dict[str, Any]] = None) -> MyDocEnvelope:
        return await self.request("DELETE", path, params=params)

    async def patch(self, path: str, json_body: dict[str, Any]) -> MyDocEnvelope:
        return await self.request("PATCH", path, json_body=json_body)

    async def request(self, method: str, path: str, *, params: Optional[dict[str, Any]] = None,
                      json_body: Optional[dict[str, Any]] = None, **_: Any) -> MyDocEnvelope:
        p = {k: v for k, v in (params or {}).items() if v is not None}
        parts = path.strip("/").split("/")
        name, item_id = parts[0], (_int(parts[1]) if len(parts) > 1 else None)
        m = method.upper()
        with self._lock:
            if m == "GET":
                handler = getattr(self, f"_get_{name.replace('-', '_')}", None)
                if handler is None:
                    raise MyDocNotFoundError("Метод недоступен в синтетическом демо-режиме.")
                return handler(p, item_id)
            if name == "appointments" and m == "POST":
                return self._create_appointment(json_body or {})
            if name == "appointments" and m == "PATCH" and item_id:
                return self._reschedule(item_id, json_body or {})
            if name == "appointments" and m == "DELETE" and item_id:
                return self._cancel(item_id)
            if name == "patients" and m == "POST":
                return _ok(self._new_patient(json_body or {}, prefix=""))
        raise MyDocNotFoundError("Метод недоступен в синтетическом демо-режиме.")

    # --- seed ------------------------------------------------------------------------------
    def _seed_journal(self) -> None:
        today = now_almaty()
        plan = [  # day offset, branch, master, service, patient, time, status
            (0, 2, 9001, 2101, 900002, "10:00", 4),
            (0, 2, 9002, 2102, 900003, "11:30", 1),
            (1, 2, 9002, 2103, SYNTHETIC_PATIENT_ID, "14:00", 1),
            (2, 19, 9101, 19101, 900004, "09:30", 1),
            (-5, 2, 9001, 2101, SYNTHETIC_PATIENT_ID, "12:00", 2),
            (-12, 19, 9102, 19102, SYNTHETIC_PATIENT_ID, "08:30", 2),
        ]
        for off, br, master, svc, pid, t, status in plan:
            day = format_almaty_date(today + timedelta(days=off))
            self._add_journal(br, master, {svc}, pid, day, _sec(t) or _WORK_FROM, status)

    def _service(self, branch_id: int, sid: int) -> Optional[dict[str, Any]]:
        return next((s for s in _SERVICES.get(branch_id, []) if s["id"] == sid), None)

    def _add_journal(self, branch_id: int, master_id: int, sids: set[int], patient_id: int, day: str,
                     start: int, status: int = 1) -> dict[str, Any]:
        duration = sum((self._service(branch_id, s) or {}).get("duration", 1800) for s in sids) or 1800
        item = {
            "id": next(self._ids), "patient_id": patient_id, "branch_id": branch_id, "master_id": master_id,
            "dateadd": almaty_day_start_ts(day), "day": almaty_day_start_ts(day),
            "timefrom": start, "timeto": start + duration, "send_notice": 1, "comment": "DEMO",
            "status": status, "rec_status": 1, "reg_from": 1, "last_update_time": "2026-12-13 09:00:00",
            "details": [
                {"detail_id": i, "service_id": s, "cost": (self._service(branch_id, s) or {}).get("cost", 0),
                 "duration": (self._service(branch_id, s) or {}).get("duration", 1800), "detail_status": 1}
                for i, s in enumerate(sorted(sids), start=1)
            ],
        }
        self._journal.append(item)
        return item

    # --- catalogs --------------------------------------------------------------------------
    def _get_branches(self, p: dict, item_id: Optional[int]) -> MyDocEnvelope:
        if item_id is not None:
            b = next((b for b in _BRANCHES if b["id"] == item_id), None)
            return _ok(b) if b else _fail(f"Данные по фильтру [{item_id}] не найдены или у вас нет прав на их просмотр.")
        return _ok(list(_BRANCHES), {"TotalCount": len(_BRANCHES), "Page": 1, "Limit": 50, "TotalPages": 1})

    def _get_countries(self, p: dict, _id: Any) -> MyDocEnvelope:
        return _ok([{"id": 1, "flag": "🇰🇿", "name": "Казахстан", "prefix": "+7", "code": "KZ", "mask": "(###) ###-##-##"}])

    def _get_patientsources(self, p: dict, _id: Any) -> MyDocEnvelope:
        return _ok([{"id": 1, "name": "Интернет"}, {"id": 2, "name": "Instagram"}, {"id": 3, "name": "Повторные"}])

    def _get_servicecategories(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id"))
        return _ok([c for b, cats in _CATEGORIES.items() if br in (None, b) for c in cats])

    def _get_services(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id"))
        out = [{**s, "branch_id": b, "status": 1, "isonline": 1} for b, ss in _SERVICES.items() if br in (None, b) for s in ss]
        if p.get("name"):
            out = [s for s in out if str(p["name"]).lower() in s["name"].lower()]
        return _ok(out)

    def _get_users(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branche_id") or p.get("branch_id"))
        return _ok([{"id": sid, "fullname": fn, "username": f"demo{sid}"} for b, st in _STAFF.items()
                    if br in (None, b) for sid, fn, _pos, _s in st])

    def _get_positions(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id"))
        names = sorted({pos for b, st in _STAFF.items() if br in (None, b) for _i, _f, pos, _s in st})
        return _ok([{"id": i + 1, "name": n, "branch_id": br} for i, n in enumerate(names)])

    def _get_userpositions(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id"))
        pos = self._get_positions(p, None).data
        ids = {x["name"]: x["id"] for x in pos}
        return _ok([{"id": sid, "user_id": sid, "pos_id": str(ids.get(ps)), "branch_id": b}
                    for b, st in _STAFF.items() if br in (None, b) for sid, _f, ps, _s in st])

    def _get_worktime(self, p: dict, _id: Any) -> MyDocEnvelope:
        br, uid, day = _int(p.get("branch_id")), _int(p.get("user_id")), _int(p.get("day"))
        out = [{"id": sid, "branch_id": b, "day": day, "doc_id": sid, "user_id": sid,
                "time_from": _WORK_FROM, "time_to": _WORK_TO, "is_staff": 1}
               for b, st in _STAFF.items() if br in (None, b) for sid, _f, _p, _s in st if uid in (None, sid)]
        return _ok(out)

    def _get_paymentchecks(self, p: dict, _id: Any) -> MyDocEnvelope:
        return _ok([])

    def _get_reviews(self, p: dict, _id: Any) -> MyDocEnvelope:
        return _ok([])

    def _get_compilereviews(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id"))
        return _ok([{"id": sid, "fullname": fn, "photo": None, "reviews_count": 0, "position": pos}
                    for b, st in _STAFF.items() if br in (None, b) for sid, fn, pos, _s in st])

    def _get_patient_seeing(self, p: dict, _id: Any) -> MyDocEnvelope:
        raise MyDocNotFoundError("Осмотры (patient-seeing) не включены в синтетическом демо-режиме.")

    # --- booking ---------------------------------------------------------------------------
    def _free_slots(self, branch_id: int, master_id: int, day: str, need: int) -> list[dict[str, Any]]:
        busy = sorted((j["timefrom"], j["timeto"]) for j in self._journal
                      if j["rec_status"] == 1 and j["master_id"] == master_id and j["branch_id"] == branch_id
                      and ts_to_almaty_date(j["day"]) == day)
        start = _WORK_FROM
        if day == format_almaty_date(now_almaty()):
            n = now_almaty()
            start = max(start, ((n.hour * 3600 + n.minute * 60) // 1800 + 1) * 1800)
        slots, cur = [], start
        for b_from, b_to in busy + [(_WORK_TO, _WORK_TO)]:
            if b_from - cur >= need:
                slots.append({"from": cur, "to": b_from, "from_time": _hhmm(cur), "to_time": _hhmm(b_from)})
            cur = max(cur, b_to)
        return slots

    def _available_dates(self) -> list[str]:
        today = now_almaty()
        return [format_almaty_date(today + timedelta(days=i)) for i in range(0, 14)
                if (today + timedelta(days=i)).weekday() != 6]

    def _staff_for(self, branch_id: int, sids: set[int]) -> list[tuple]:
        return [s for s in _STAFF.get(branch_id, []) if not sids or sids <= s[3]]

    def _get_bookingservices(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id")) or 0
        wanted, staff_id = _csv_ids(p.get("service_ids")), _int(p.get("staff_id"))
        staff_services = {s for st in _STAFF.get(br, []) if staff_id in (None, st[0]) for s in st[3]}
        services = [s for s in _SERVICES.get(br, []) if s["id"] in staff_services and (not wanted or s["id"] in wanted)]
        first = self._available_dates()[0]
        out = [{**s, "branch_id": br, "minCost": s["cost"], "maxCost": s["cost"], "isonline": 1, "status": 1,
                "slots_count": 12, "max_window": _WORK_TO - _WORK_FROM, "first_date": first} for s in services]
        cats = {s["cat_id"] for s in services}
        return _ok({"categories": [c for c in _CATEGORIES.get(br, []) if c["id"] in cats], "services": out})

    def _get_bookingstaff(self, p: dict, _id: Any) -> MyDocEnvelope:
        br = _int(p.get("branch_id")) or 0
        sids = _csv_ids(p.get("service_ids"))
        out = []
        for sid, fn, pos, svc in self._staff_for(br, sids):
            chosen = [self._service(br, s) for s in sids] if sids else []
            out.append({"id": sid, "fullname": fn, "position": pos, "photo": None, "reviews_count": 0, "rating": None,
                        "duration": sum(c["duration"] for c in chosen if c) or None,
                        "cost": sum(c["cost"] for c in chosen if c) or None, "sort": "1"})
        return _ok(out)

    def _get_bookingavailability(self, p: dict, _id: Any) -> MyDocEnvelope:
        br, master = _int(p.get("branch_id")) or 0, _int(p.get("staff_id")) or 0
        sids = _csv_ids(p.get("service_ids"))
        dates = self._available_dates()
        day = str(p.get("datetime") or dates[0])[:10]
        if almaty_day_start_ts(day) is None:
            return _fail("datetime должен быть в формате YYYY-MM-DD.")
        need = sum((self._service(br, s) or {}).get("duration", 1800) for s in sids) or 1800
        slots = self._free_slots(br, master, day, need) if day in dates else []
        return _ok({"date": day, "date_ts": almaty_day_start_ts(day), "master_id": master,
                    "service_ids": sorted(sids), "min_duration": need, "slots": slots, "available_dates": dates})

    def _slot_ok(self, br: int, master: int, sids: set[int], day: str, time_from: str) -> Optional[int]:
        start = _sec(time_from)
        if start is None or day not in self._available_dates():
            return None
        need = sum((self._service(br, s) or {}).get("duration", 1800) for s in sids) or 1800
        for s in self._free_slots(br, master, day, need):
            if s["from"] <= start and start + need <= s["to"]:
                return start
        return None

    def _new_patient(self, body: dict, prefix: str = "cl_") -> dict[str, Any]:
        pat = {"id": next(self._patient_ids), "branch_id": _int(body.get("branch_id")),
               "fio": f"{str(body.get(prefix + 'name') or body.get('fio') or 'Пациент')[:80]} (DEMO)",
               "phone": normalize_phone_digits(str(body.get(prefix + "phone") or body.get("phone") or "")),
               "iin": "000000000000", "dob": body.get(prefix + "dob") or body.get("dob"), "sex": 1, "resident": 1,
               "online_access": 1, "send_notice": 1, "last_update_time": "2026-12-13 09:00:00"}
        self._patients.append(pat)
        return pat

    def _create_appointment(self, body: dict) -> MyDocEnvelope:
        br, master = _int(body.get("branch_id")) or 0, _int(body.get("master_id")) or 0
        sids = _csv_ids(body.get("service_ids"))
        if br not in _SERVICES or not sids or not any(st[0] == master and sids <= st[3] for st in _STAFF[br]):
            return _fail("Одна или несколько услуг недоступны для выбранного мастера/филиала.")
        day = str(body.get("day") or "")[:10]
        start = self._slot_ok(br, master, sids, day, str(body.get("time_from") or ""))
        if start is None:
            return _fail("Выбранное время недоступно (нет подходящего окна).")
        cl_id = _int(body.get("cl_id"))
        if cl_id is not None:
            if not any(p["id"] == cl_id for p in self._patients):
                return _fail("Пациент не найден.")
        else:
            cl_id = self._new_patient(body)["id"]
        item = self._add_journal(br, master, sids, cl_id, day, start)
        return _ok({"id": item["id"], "token": "synthetic", "day": day, "time_from": _hhmm(item["timefrom"]),
                    "time_to": _hhmm(item["timeto"]), "master_id": master, "branch_id": br, "patient_id": cl_id,
                    "service_ids": sorted(sids)})

    def _find(self, appointment_id: int) -> Optional[dict[str, Any]]:
        return next((j for j in self._journal if j["id"] == appointment_id and j["rec_status"] == 1), None)

    def _reschedule(self, appointment_id: int, body: dict) -> MyDocEnvelope:
        item = self._find(appointment_id)
        if item is None:
            return _fail("Запись не найдена.")
        sids = _csv_ids(body.get("service_ids")) or {d["service_id"] for d in item["details"]}
        master = _int(body.get("master_id")) or item["master_id"]
        day = str(body.get("day") or "")[:10]
        item["rec_status"] = 0  # free its own slot while checking
        start = self._slot_ok(item["branch_id"], master, sids, day, str(body.get("time_from") or ""))
        item["rec_status"] = 1
        if start is None:
            return _fail("Выбранное время недоступно (нет подходящего окна).")
        duration = item["timeto"] - item["timefrom"]
        item.update({"day": almaty_day_start_ts(day), "timefrom": start, "timeto": start + duration, "master_id": master})
        return _ok({"id": appointment_id, "day": day, "time_from": _hhmm(start), "time_to": _hhmm(start + duration)})

    def _cancel(self, appointment_id: int) -> MyDocEnvelope:
        item = self._find(appointment_id)
        if item is None:
            return _fail("Запись не найдена.")
        item["rec_status"] = 0
        return _ok({"id": appointment_id, "rec_status": 0})

    # --- journal & patients ----------------------------------------------------------------
    def _get_journal(self, p: dict, _id: Any) -> MyDocEnvelope:
        items = list(self._journal)
        for key in ("id", "branch_id", "patient_id", "master_id", "status", "rec_status"):
            v = _int(p.get(key))
            if v is not None:
                items = [j for j in items if j.get(key) == v]
        if p.get("day"):
            raw = str(p["day"])
            day = raw[:10] if "-" in raw else ts_to_almaty_date(_int(raw))
            items = [j for j in items if ts_to_almaty_date(j["day"]) == day]
        items.sort(key=lambda j: (j["day"], j["timefrom"]))
        return _ok([dict(j) for j in items], {"Limit": 50, "TotalCount": len(items), "NextCursor": None, "HasMore": False})

    def _get_patients(self, p: dict, _id: Any) -> MyDocEnvelope:
        items = list(self._patients)
        if _int(p.get("id")) is not None:
            items = [x for x in items if x["id"] == _int(p["id"])]
        if _int(p.get("branch_id")) is not None:
            items = [x for x in items if x["branch_id"] in (None, _int(p["branch_id"]))]
        if p.get("phone"):
            digits = normalize_phone_digits(str(p["phone"]))
            items = [x for x in items if x["phone"] == digits]
        if p.get("fio"):
            items = [x for x in items if str(p["fio"]).lower() in x["fio"].lower()]
        if p.get("iin"):
            items = [x for x in items if x["iin"] == str(p["iin"])]
        limit = _int(p.get("limit")) or 30
        return _ok([dict(x) for x in items[:limit]], {"Limit": limit, "TotalCount": len(items), "NextCursor": None, "HasMore": False})
