import pytest

from app.core.config import get_settings
from app.core.throttle import login_throttle


@pytest.fixture(autouse=True)
def _reset_global_state():
    login_throttle.reset()
    get_settings.cache_clear()
    yield
    login_throttle.reset()
    get_settings.cache_clear()
