"""Test safety net.

Tests must not reach the network and must not read or write the real `data/` folders.
Before this existed, a test that assumed a city had no perimeter kept running after
that city's perimeter was acquired, and quietly downloaded a 135 MB raster tile.

Network access is now an error in every test. A test that genuinely needs it has to
say so with `@pytest.mark.network`, and none does.
"""

from __future__ import annotations

import urllib.request

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "network: the test is allowed to reach the network")


@pytest.fixture(autouse=True)
def _no_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.node.get_closest_marker("network"):
        return

    def blocked(*args, **kwargs):  # noqa: ANN002, ANN003
        target = args[0] if args else kwargs.get("url")
        url = getattr(target, "full_url", target)
        raise AssertionError(f"network access attempted during a test: {url}")

    monkeypatch.setattr(urllib.request, "urlopen", blocked)
