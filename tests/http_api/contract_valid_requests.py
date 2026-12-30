from contract_seed import NoonClock, event, seeded_events, voice_turn

COOP = {"id": "coop", "name": "Coop", "wifi_ssid": "CoopGuest", "latitude": 43.8, "longitude": 11.2}
SHOPPING_SERVICE = {
    "id": "spesa-mcp",
    "name": "Spesa",
    "url": "https://spesa.local/mcp",
    "token": "secret-token",
    "domains": ["shopping"],
    "places": ["Coop"],
}
HOME_SERVICE = {"id": "casa-mcp", "name": "Home Assistant", "url": "https://casa.local/mcp"}


def valid_requests(clock: NoonClock) -> list[tuple[str, str, str, dict]]:
    offset = {"tz_offset_minutes": clock.offset_minutes}
    batch = {**offset, "events": seeded_events(clock)}
    repeated = {**offset, "events": [batch["events"][0], event("odd-1", "unknown_kind", clock.at(11), {})]}
    while_paused = {**offset, "events": [voice_turn("turn-paused", clock.at(11, 59), "Ciao", "Ciao.")]}
    bare_list = [voice_turn("turn-bare", clock.at(11, 59), "Prenota la cena", "Fatto.")]
    spoken = {**offset, "place": "Coop", "query": "spesa"}
    near_coop = {**offset, "lat": "43.8", "lon": "11.2"}
    on_coop_wifi = {**offset, "wifi_ssid": '"CoopGuest"'}
    return [
        ("GET /health", "GET", "/health", {}),
        ("POST /genius/places", "POST", "/genius/places", {"json": {**COOP, "radius_meters": 200}}),
        ("POST /genius/places defaults", "POST", "/genius/places", {"json": {"id": "ufficio", "name": " Ufficio "}}),
        ("POST /genius/services", "POST", "/genius/services", {"json": SHOPPING_SERVICE}),
        ("POST /genius/services defaults", "POST", "/genius/services", {"json": HOME_SERVICE}),
        ("POST /genius/events", "POST", "/genius/events", {"json": batch}),
        ("POST /genius/events duplicate", "POST", "/genius/events", {"json": repeated}),
        ("GET /genius/context by place", "GET", "/genius/context", {"params": spoken}),
        ("GET /genius/context by coordinates", "GET", "/genius/context", {"params": near_coop}),
        ("GET /genius/context by wifi", "GET", "/genius/context", {"params": on_coop_wifi}),
        ("POST /genius/distill", "POST", "/genius/distill", {"json": offset}),
        ("GET /genius/places", "GET", "/genius/places", {}),
        ("GET /genius/services", "GET", "/genius/services", {}),
        ("GET /genius/export", "GET", "/genius/export", {}),
        ("DELETE /genius/privacy/forget today", "DELETE", "/genius/privacy/forget", {"params": offset}),
        ("DELETE /genius/privacy/forget a day", "DELETE", "/genius/privacy/forget", {"params": {"day": "2001-02-03"}}),
        ("POST /genius/privacy/pause", "POST", "/genius/privacy/pause", {"json": {"minutes": 30}}),
        ("POST /genius/events while paused", "POST", "/genius/events", {"json": while_paused}),
        ("GET /genius/context while paused", "GET", "/genius/context", {"params": offset}),
        ("POST /genius/privacy/pause resume", "POST", "/genius/privacy/pause", {"json": {"minutes": 0}}),
        ("POST /genius/events bare list", "POST", "/genius/events", {"json": bare_list}),
    ]
