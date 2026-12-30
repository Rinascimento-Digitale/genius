from contract_file import assert_matches_contract
from contract_invalid_requests import INVALID_REQUESTS
from contract_responses import observe
from contract_seed import NoonClock
from contract_valid_requests import valid_requests
from starlette.routing import Route
from starlette.testclient import TestClient

IMPLICIT_METHODS = {"HEAD"}
MCP_PROTOCOL = {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0"}}


def route_methods(client: TestClient) -> dict[str, list[str]]:
    methods: dict[str, set[str]] = {}
    for route in client.app.routes:
        if isinstance(route, Route):
            methods.setdefault(route.path, set()).update(route.methods - IMPLICIT_METHODS)
    return {path: sorted(names) for path, names in methods.items()}


def argument_contract(name: str, schema: dict, required: list[str]) -> dict:
    described = {"required": name in required}
    if "default" in schema:
        described["default"] = schema["default"]
    described["type"] = {key: value for key, value in schema.items() if key not in ("title", "default")}
    return described


def tool_contract(tool: dict) -> dict:
    schema = tool["inputSchema"]
    required = schema.get("required", [])
    arguments = {name: argument_contract(name, item, required) for name, item in schema["properties"].items()}
    return {"description": tool.get("description"), "arguments": arguments}


def mcp_contract(client: TestClient) -> dict:
    headers = {"Accept": "application/json, text/event-stream"}
    opening = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": MCP_PROTOCOL}
    opened = client.post("/mcp", headers=headers, json=opening, follow_redirects=False)
    headers["mcp-session-id"] = opened.headers["mcp-session-id"]
    client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    listed = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    result = listed.json()["result"]
    assert not result.get("nextCursor"), "the tool list is paginated"
    server = opened.json()["result"]
    identity = {"name": server["serverInfo"]["name"], "instructions": server.get("instructions")}
    return {"server": identity, **{f"tool {tool['name']}": tool_contract(tool) for tool in result["tools"]}}


def test_routes_and_methods(client: TestClient):
    assert_matches_contract("routes", route_methods(client))


def test_mcp_tools_and_arguments(client: TestClient):
    assert_matches_contract("mcp", mcp_contract(client))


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
