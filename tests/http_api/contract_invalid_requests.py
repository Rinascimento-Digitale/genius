LARGEST_AUDIO = bytes(5 * 1024 * 1024)
OVERSIZED_AUDIO = LARGEST_AUDIO + bytes(1)
NOT_JSON = {"content": b"not json"}
SERVICE = {"id": "x", "name": "X", "url": "https://x.local"}


def post(path: str, body: object) -> tuple[str, str, dict]:
    return "POST", f"/genius/{path}", {"json": body}


def raw_post(path: str, options: dict) -> tuple[str, str, dict]:
    return "POST", f"/genius/{path}", options


def context(**params: str) -> tuple[str, str, dict]:
    return "GET", "/genius/context", {"params": params}


def forget(**params: str) -> tuple[str, str, dict]:
    return "DELETE", "/genius/privacy/forget", {"params": params}


def audio(content: bytes, **headers: str) -> tuple[str, str, dict]:
    named = {f"x-genius-{name.replace('_', '-')}": value for name, value in headers.items()}
    return "POST", "/genius/audio-turn", {"content": content, "headers": named}


INVALID_REQUESTS = {
    "events: not JSON": raw_post("events", NOT_JSON),
    "events: body is a string": post("events", "text"),
    "events: events is not a list": post("events", {"events": "x"}),
    "events: offset not a number": post("events", {"events": [], "tz_offset_minutes": "abc"}),
    "events: offset is a list": post("events", {"events": [], "tz_offset_minutes": []}),
    "events: offset out of range": post("events", {"events": [], "tz_offset_minutes": 841}),
    "events: wrong method": ("GET", "/genius/events", {}),
    "context: latitude not a number": context(lat="north"),
    "context: longitude not a number": context(lon="west"),
    "context: offset not a number": context(tz_offset_minutes="abc"),
    "context: offset out of range": context(tz_offset_minutes="-841"),
    "distill: not JSON": raw_post("distill", NOT_JSON),
    "distill: body is not an object": post("distill", []),
    "distill: offset out of range": post("distill", {"tz_offset_minutes": 900}),
    "places: not JSON": raw_post("places", NOT_JSON),
    "places: body is not an object": post("places", []),
    "places: missing id": post("places", {"name": "X"}),
    "places: missing name": post("places", {"id": "x"}),
    "places: latitude not a number": post("places", {"id": "x", "name": "X", "latitude": "north"}),
    "places: longitude not a number": post("places", {"id": "x", "name": "X", "longitude": [1]}),
    "places: radius not a number": post("places", {"id": "x", "name": "X", "radius_meters": "wide"}),
    "services: not JSON": raw_post("services", NOT_JSON),
    "services: body is not an object": post("services", []),
    "services: missing id": post("services", {"name": "X", "url": "https://x.local"}),
    "services: missing name": post("services", {"id": "x", "url": "https://x.local"}),
    "services: missing url": post("services", {"id": "x", "name": "X"}),
    "services: domains is not a list": post("services", {**SERVICE, "domains": "bad"}),
    "services: domains are not strings": post("services", {**SERVICE, "domains": [1, 2]}),
    "services: places is not a list": post("services", {**SERVICE, "places": {"a": "b"}}),
    "pause: not JSON": raw_post("privacy/pause", NOT_JSON),
    "pause: body is not an object": post("privacy/pause", []),
    "pause: minutes not a number": post("privacy/pause", {"minutes": "abc"}),
    "pause: minutes is null": post("privacy/pause", {"minutes": None}),
    "forget: offset not a number": forget(tz_offset_minutes="abc"),
    "forget: offset out of range": forget(tz_offset_minutes="900"),
    "turn: not JSON": raw_post("turn", NOT_JSON),
    "turn: body is not an object": post("turn", []),
    "turn: missing text": post("turn", {}),
    "turn: blank text": post("turn", {"text": "   "}),
    "turn: latitude not a number": post("turn", {"text": "ciao", "latitude": "north"}),
    "turn: longitude not a number": post("turn", {"text": "ciao", "longitude": "west"}),
    "turn: offset out of range": post("turn", {"text": "ciao", "tz_offset_minutes": 900}),
    "turn: LLM address not configured": post("turn", {"text": "ciao"}),
    "audio turn: empty body": audio(b""),
    "audio turn: body at the size limit": audio(LARGEST_AUDIO),
    "audio turn: body too large": audio(OVERSIZED_AUDIO),
    "audio turn: latitude not a number": audio(b"wav", latitude="north"),
    "audio turn: longitude not a number": audio(b"wav", longitude="west"),
    "audio turn: offset not a number": audio(b"wav", tz_offset="abc"),
    "audio turn: STT address not configured": audio(b"wav"),
}
