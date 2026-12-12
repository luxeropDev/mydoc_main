import time
from typing import Any, Optional


class TTLCache:
    """Simple in-memory TTL cache for MyDoc reference catalogs (branches, countries, services, users)."""

    def __init__(self, default_ttl_sec: int = 300) -> None:
        self._default_ttl_sec = max(1, default_ttl_sec)
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl_sec: Optional[int] = None) -> None:
        ttl = self._default_ttl_sec if ttl_sec is None else max(1, ttl_sec)
        self._store[key] = (time.monotonic() + ttl, value)

    def invalidate_prefix(self, prefix: str) -> None:
        keys = [k for k in self._store if k.startswith(prefix)]
        for k in keys:
            self._store.pop(k, None)

    def clear(self) -> None:
        self._store.clear()
