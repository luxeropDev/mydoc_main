import asyncio
import json
from typing import Any, Optional
import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    AppError,
    MyDocConfigError,
    MyDocRateLimitError,
    MyDocUpstreamError,
)
from app.core.logging import get_logger
from app.integrations.cache import TTLCache
from app.integrations.rate_limiter import SerializedRateLimiter
from app.integrations.response_parser import MyDocEnvelope, parse_mydoc_response

logger = get_logger(__name__)


_SENSITIVE_PARAM_KEYS = {
    "iin",
    "phone",
    "fio",
    "cl_name",
    "cl_dob",
    "cl_iin",
    "cl_phone",
    "cl_passport",
    "password",
    "token",
    "authorization",
    "session_token",
}


def _sanitize_log_params(params: dict[str, Any]) -> dict[str, Any]:
    return {
        k: ("***" if k.lower() in _SENSITIVE_PARAM_KEYS else v)
        for k, v in params.items()
    }


class MyDocClient:
    """Centralized, rate-limited HTTP client for MyDoc REST API v1.1."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._rate_limiter = SerializedRateLimiter(self._settings.mydoc_rate_limit_interval_sec)
        self._cache = TTLCache(default_ttl_sec=self._settings.mydoc_cache_ttl_sec)
        self._inflight_gets: dict[str, asyncio.Future[MyDocEnvelope]] = {}
        self._transport = transport
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._settings.mydoc_api_base_url.rstrip("/") + "/",
                timeout=self._settings.mydoc_request_timeout_sec,
                transport=self._transport,
                headers={"Accept": "application/json"},
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()

    def _build_cache_key(self, path: str, params: Optional[dict[str, Any]]) -> str:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        return f"{path}?{json.dumps(clean_params, sort_keys=True, ensure_ascii=False)}"

    def invalidate_cache(self, prefix: str = "") -> None:
        if prefix:
            self._cache.invalidate_prefix(prefix)
        else:
            self._cache.clear()

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
        use_cache: bool = False,
        cache_ttl_sec: Optional[int] = None,
        max_get_retries: int = 2,
    ) -> MyDocEnvelope:
        if not self._settings.has_mydoc_token:
            raise MyDocConfigError()

        method_upper = method.upper()
        if method_upper != "GET" and not self._settings.mydoc_live_writes_enabled:
            # Nothing is sent: a tester or a demo can never create/change real MIS records by accident.
            raise AppError(
                "Запись в реальную МИС MyDoc отключена на этом сервере (MYDOC_LIVE_WRITES_ENABLED=false). "
                "Для демонстрации используйте синтетический режим.",
                status_code=403,
                code="LIVE_WRITES_DISABLED",
            )
        clean_path = path.lstrip("/")
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        cache_key = ""
        if method_upper == "GET" and use_cache:
            cache_key = self._build_cache_key(clean_path, clean_params)
            cached = self._cache.get(cache_key)
            if cached is not None:
                return cached
            # Deduplicate identical concurrent cacheable GET requests (single-flight)
            inflight = self._inflight_gets.get(cache_key)
            if inflight is not None:
                return await asyncio.shield(inflight)

        # IMPORTANT: MyDoc docs require Authorization: <TOKEN> WITHOUT "Bearer" prefix.
        headers = {"Authorization": self._settings.mydoc_api_token.strip()}
        if json_body is not None:
            headers["Content-Type"] = "application/json"

        attempts = (max_get_retries + 1) if method_upper == "GET" else 1
        last_exc: Optional[Exception] = None

        future: Optional[asyncio.Future[MyDocEnvelope]] = None
        if method_upper == "GET" and use_cache and cache_key:
            future = asyncio.get_running_loop().create_future()
            self._inflight_gets[cache_key] = future

        try:
            for attempt in range(attempts):
                await self._rate_limiter.acquire()
                try:
                    logger.info(
                        "MyDoc API request",
                        extra={
                            "extra_data": {
                                "method": method_upper,
                                "path": clean_path,
                                "params": _sanitize_log_params(clean_params),
                            }
                        },
                    )
                    resp = await self._get_client().request(
                        method=method_upper,
                        url=clean_path,
                        params=clean_params or None,
                        json=json_body,
                        headers=headers,
                    )
                    try:
                        payload = resp.json()
                    except ValueError:
                        payload = None

                    envelope = parse_mydoc_response(resp.status_code, payload)
                    if method_upper == "GET" and use_cache and cache_key:
                        self._cache.set(cache_key, envelope, ttl_sec=cache_ttl_sec)
                    if future is not None and not future.done():
                        future.set_result(envelope)
                    return envelope

                except (MyDocRateLimitError, MyDocUpstreamError, httpx.TimeoutException, httpx.TransportError) as exc:
                    last_exc = exc
                    if attempt + 1 < attempts:
                        backoff = 0.6 * (2 ** attempt)
                        logger.warning(
                            "Retrying safe MyDoc GET request",
                            extra={"extra_data": {"path": clean_path, "attempt": attempt + 1, "backoff_sec": backoff}},
                        )
                        await asyncio.sleep(backoff)
                        continue
                    if isinstance(exc, (httpx.TimeoutException, httpx.TransportError)):
                        final_exc = MyDocUpstreamError(
                            "Не удалось подключиться к серверу MyDoc. Проверьте сеть и попробуйте снова."
                        )
                        if future is not None and not future.done():
                            future.set_exception(final_exc)
                        raise final_exc from exc
                    if future is not None and not future.done():
                        future.set_exception(exc)
                    raise
                except Exception as exc:
                    if future is not None and not future.done():
                        future.set_exception(exc)
                    raise

            final_err = last_exc or MyDocUpstreamError()
            if future is not None and not future.done():
                future.set_exception(final_err)
            raise final_err
        finally:
            if future is not None and cache_key:
                self._inflight_gets.pop(cache_key, None)
                if future.done() and not future.cancelled():
                    # Retrieve exception so asyncio does not log "Future exception was never retrieved"
                    future.exception()

    async def get(
        self,
        path: str,
        params: Optional[dict[str, Any]] = None,
        *,
        use_cache: bool = False,
        cache_ttl_sec: Optional[int] = None,
    ) -> MyDocEnvelope:
        return await self.request("GET", path, params=params, use_cache=use_cache, cache_ttl_sec=cache_ttl_sec)

    async def post(self, path: str, json_body: dict[str, Any]) -> MyDocEnvelope:
        return await self.request("POST", path, json_body=json_body, use_cache=False)

    async def delete(self, path: str, params: Optional[dict[str, Any]] = None) -> MyDocEnvelope:
        return await self.request("DELETE", path, params=params, use_cache=False)

    async def patch(self, path: str, json_body: dict[str, Any]) -> MyDocEnvelope:
        return await self.request("PATCH", path, json_body=json_body, use_cache=False)


_shared_client: Optional[MyDocClient] = None
_shared_synthetic: Optional[Any] = None


def get_mydoc_client() -> MyDocClient:
    """Real MyDoc client, or the in-process synthetic one when MYDOC_MODE=synthetic.

    In synthetic mode the real client is never constructed, so the token is never read and no
    request can leave the process towards api.my-doc.kz.
    """
    global _shared_client, _shared_synthetic
    settings = get_settings()
    if settings.is_synthetic_mydoc:
        if _shared_synthetic is None:
            from app.integrations.synthetic_mydoc import SyntheticMyDocClient

            _shared_synthetic = SyntheticMyDocClient(demo_patient_phone=settings.demo_patient_phone)
        return _shared_synthetic  # type: ignore[return-value]
    if _shared_client is None:
        _shared_client = MyDocClient()
    return _shared_client


def reset_mydoc_clients() -> None:
    global _shared_client, _shared_synthetic
    _shared_client = None
    _shared_synthetic = None
