import time

import pytest
from contract_file import assert_matches_contract
from contract_invalid_requests import INVALID_REQUESTS
from contract_mcp import FROZEN_NOW, calls_contract, listing_contract
from contract_responses import observe
from contract_seed import NoonClock
from contract_valid_requests import valid_requests
from starlette.routing import Route
from starlette.testclient import TestClient

IMPLICIT_METHODS = {"HEAD"}


def route_methods(client: TestClient) -> dict[str, list[str]]:
    methods: dict[str, set[str]] = {}
    for route in client.app.routes:
        if isinstance(route, Route):
            methods.setdefault(route.path, set()).update(route.methods - IMPLICIT_METHODS)
    return {path: sorted(names) for path, names in methods.items()}


@pytest.fixture
def frozen_clock(monkeypatch: pytest.MonkeyPatch) -> NoonClock:
    monkeypatch.setattr(time, "time", FROZEN_NOW.timestamp)
    return NoonClock(FROZEN_NOW)


def test_routes_and_methods(client: TestClient):
    assert_matches_contract("routes", route_methods(client))


def test_mcp_tools_and_arguments(client: TestClient):
    assert_matches_contract("mcp", listing_contract(client))


def test_mcp_tool_calls(client: TestClient, frozen_clock: NoonClock):
    assert_matches_contract("mcp_calls", calls_contract(client, frozen_clock))


def test_valid_requests(client: TestClient):
    clock = NoonClock()
    days = clock.seeded_days()

    observed = {
        name: observe(client, method, url, options, days) for name, method, url, options in valid_requests(clock)
    }

    assert_matches_contract("valid_requests", observed)


def test_invalid_requests(client: TestClient):
    observed = {
        name: observe(client, method, url, options, set()) for name, (method, url, options) in INVALID_REQUESTS.items()
    }

    assert_matches_contract("invalid_requests", observed)
