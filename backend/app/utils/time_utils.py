from datetime import datetime, timedelta, timezone
from typing import Optional

ALMATY_TZ = timezone(timedelta(hours=5), name="Asia/Almaty")


def now_almaty() -> datetime:
    return datetime.now(ALMATY_TZ)


def format_almaty_datetime(dt: datetime) -> str:
    """MyDoc format: YYYY-MM-DD HH:MM:SS (Asia/Almaty, without Z or +05:00)."""
    return dt.astimezone(ALMATY_TZ).strftime("%Y-%m-%d %H:%M:%S")


def format_almaty_date(dt: datetime) -> str:
    return dt.astimezone(ALMATY_TZ).strftime("%Y-%m-%d")


def ts_to_almaty_date(ts: Optional[int | str]) -> Optional[str]:
    if ts is None:
        return None
    if isinstance(ts, str):
        if len(ts) >= 10 and ts[4] == "-" and ts[7] == "-":
            return ts[:10]
        try:
            ts = int(ts)
        except ValueError:
            return None
    if ts <= 0:
        return None
    return datetime.fromtimestamp(ts, tz=ALMATY_TZ).strftime("%Y-%m-%d")


# Live MyDoc API v1.1 returns journal ``timefrom/timeto`` and worktime ``time_from/time_to`` as
# SECONDS SINCE MIDNIGHT (e.g. 50400 == 14:00), while the docs' examples show full epochs.
# Anything below two days is therefore a time-of-day offset, never an epoch (verified against a
# real appointment booked for 14:00: journal timefrom == 50400).
_SECONDS_OF_DAY_LIMIT = 2 * 86400


def ts_to_almaty_time(ts: Optional[int | str]) -> Optional[str]:
    if ts is None:
        return None
    if isinstance(ts, str):
        if len(ts) == 5 and ts[2] == ":":
            return ts
        try:
            ts = int(ts)
        except ValueError:
            return None
    if ts <= 0:
        return None
    if ts < _SECONDS_OF_DAY_LIMIT:
        hours, rem = divmod(int(ts), 3600)
        return f"{hours:02d}:{rem // 60:02d}"
    return datetime.fromtimestamp(ts, tz=ALMATY_TZ).strftime("%H:%M")


def ts_to_almaty_datetime(ts: Optional[int | str]) -> Optional[str]:
    if ts is None:
        return None
    if isinstance(ts, str):
        try:
            ts = int(ts)
        except ValueError:
            return ts
    if ts <= 0:
        return None
    return datetime.fromtimestamp(ts, tz=ALMATY_TZ).strftime("%Y-%m-%d %H:%M:%S")


def almaty_day_start_ts(day: Optional[str]) -> Optional[int]:
    """'YYYY-MM-DD' -> unix timestamp of 00:00 Asia/Almaty (MyDoc /worktime ``day`` filter)."""
    if not day:
        return None
    try:
        d = datetime.strptime(day.strip()[:10], "%Y-%m-%d")
    except ValueError:
        return None
    return int(d.replace(tzinfo=ALMATY_TZ).timestamp())
