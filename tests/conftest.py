"""What the tests of qBittorrent need."""

import pytest
from pytest_homeassistant_app import AppDefaults


@pytest.fixture
def app_defaults() -> AppDefaults:
    """The web interface is also available without Ingress, which is off by default."""
    return {"ports": {"8080/tcp": 18000}}
