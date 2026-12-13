"""In-process login throttle (single-process only; see KNOWN_LIMITATIONS.md).

Tracks failed attempts per key (client IP + normalized phone digits). For multi-worker
deployments replace the backing dict with a shared store (Redis/SQLite) behind the same interface.
"""
import threading
import time
from typing import Optional


class LoginThrottle:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._failures: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}

    def retry_after(self, key: str, *, now: Optional[float] = None) -> int:
        now = time.monotonic() if now is None else now
        with self._lock:
            until = self._locked_until.get(key, 0.0)
            if until > now:
                return max(1, int(until - now))
            if until:
                self._locked_until.pop(key, None)
            return 0

    def record_failure(self, key: str, *, max_failures: int, window_sec: int, now: Optional[float] = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = [t for t in self._failures.get(key, []) if now - t < window_sec]
            hits.append(now)
            self._failures[key] = hits
            if len(hits) >= max_failures:
                self._locked_until[key] = now + window_sec
                self._failures.pop(key, None)
            if len(self._failures) > 10_000:  # bound memory
                self._failures.clear()

    def record_success(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()


login_throttle = LoginThrottle()
