import pytest

from app.core import security
from app.core.config import get_settings
from app.core.throttle import login_throttle


def _reset_singletons() -> None:
    from app.api.v1 import mydoc
    from app.services import local_records_service, protocol_service, smart_visit_service
    from app.services.ai import protocol_service as ai_protocol_service

    protocol_service._protocol_service = None
    smart_visit_service._smart_visit_service = None
    local_records_service.reset_local_records_service()
    ai_protocol_service.reset_ai_protocol_service()
    mydoc.booking_idempotency.reset()
    security.reset_revocation_store()
    from app.integrations.mydoc_client import reset_mydoc_clients

    reset_mydoc_clients()


@pytest.fixture(autouse=True)
def _reset_global_state(tmp_path, monkeypatch):
    # Never let the test-suite touch the developer's real local medical DB (backend/data/).
    monkeypatch.setenv("LOCAL_STORAGE_DIR", str(tmp_path / "data"))
    # Mock transports only; the default (false) is asserted in test_release_hardening.py.
    monkeypatch.setenv("MYDOC_LIVE_WRITES_ENABLED", "true")
    login_throttle.reset()
    get_settings.cache_clear()
    _reset_singletons()
    yield
    login_throttle.reset()
    get_settings.cache_clear()
    _reset_singletons()
