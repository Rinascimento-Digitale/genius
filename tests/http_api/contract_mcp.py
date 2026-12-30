import json
from datetime import UTC, datetime

from contract_responses import is_record_time, masked
from contract_seed import NoonClock, seeded_events
from contract_valid_requests import COOP, HOME_SERVICE, SHOPPING_SERVICE
from starlette.testclient import TestClient

FROZEN_NOW = datetime(2030, 6, 15, 12, tzinfo=UTC)
MCP_PROTOCOL = {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1.0"}}
RECORDED_TURN = {
    "kind": "voice_turn",
    "payload": {"user_text": "Compra il pane", "assistant_text": "Va bene."},
    "place": "Coop",
    "event_id": "mcp-turn",
}
TOOL_CALLS = (
    ("record_event", "record_event", RECORDED_TURN),
    ("get_context", "get_context", {"current_place": "Coop", "query": "spesa"}),
    ("list_places", "list_places", {}),
    ("list_services", "list_services", {}),
    ("distill_day", "distill_day", {}),
    ("pause_learning", "pause_learning", {"minutes": 45}),
    ("forget_today with a day", "forget_today", {"day": "2030-06-13"}),
    ("forget_today", "forget_today", {}),
)


def open_session(client: TestClient) -> tuple[dict[str, str], dict]:
    headers = {"Accept": "application/json, text/event-stream"}
    opening = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": MCP_PROTOCOL}
    opened = client.post("/mcp", headers=headers, json=opening, follow_redirects=False)
    headers["mcp-session-id"] = opened.headers["mcp-session-id"]
    client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    return headers, opened.json()["result"]


def request_result(client: TestClient, headers: dict[str, str], request_id: int, method: str, params: dict) -> dict:
    message = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    return client.post("/mcp", headers=headers, json=message).json()["result"]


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


def listing_contract(client: TestClient) -> dict:
    headers, server = open_session(client)
    result = request_result(client, headers, 2, "tools/list", {})
    assert not result.get("nextCursor"), "the tool list is paginated"
    identity = {"name": server["serverInfo"]["name"], "instructions": server.get("instructions")}
    return {"server": identity, **{f"tool {tool['name']}": tool_contract(tool) for tool in result["tools"]}}


def observed_call(result: dict) -> dict:
    texts = [block["text"] for block in result["content"]]
    values = texts if result["isError"] else [json.loads(text) for text in texts]
    seen = {"isError": result["isError"], "content": masked(values, is_record_time)}
    if "structuredContent" in result:
        seen["structuredContent"] = masked(result["structuredContent"], is_record_time)
    return seen


def seed(client: TestClient, clock: NoonClock) -> None:
    client.post("/genius/places", json={**COOP, "radius_meters": 200})
    for service in (SHOPPING_SERVICE, HOME_SERVICE):
        client.post("/genius/services", json=service)
    batch = {"tz_offset_minutes": clock.offset_minutes, "events": seeded_events(clock)}
    client.post("/genius/events", json=batch)


def calls_contract(client: TestClient, clock: NoonClock) -> dict:
    seed(client, clock)
    headers, _ = open_session(client)
    observed = {}
    for request_id, (entry, tool, arguments) in enumerate(TOOL_CALLS, start=2):
        params = {"name": tool, "arguments": arguments}
        observed[entry] = observed_call(request_result(client, headers, request_id, "tools/call", params))
    return observed
