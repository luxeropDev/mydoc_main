import asyncio
import time


class SerializedRateLimiter:
    """Centralized request scheduler enforcing a configurable minimum interval between MyDoc API calls."""

    def __init__(self, min_interval_sec: float = 0.35) -> None:
        self._min_interval_sec = max(0.0, float(min_interval_sec))
        self._lock = asyncio.Lock()
        self._last_request_monotonic: float = 0.0

    @property
    def min_interval_sec(self) -> float:
        return self._min_interval_sec

    async def acquire(self) -> None:
        async with self._lock:
            if self._min_interval_sec > 0 and self._last_request_monotonic > 0:
                elapsed = time.monotonic() - self._last_request_monotonic
                wait_for = self._min_interval_sec - elapsed
                if wait_for > 0:
                    await asyncio.sleep(wait_for)
            self._last_request_monotonic = time.monotonic()
