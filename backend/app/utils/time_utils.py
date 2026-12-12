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
