import re
from collections.abc import Callable
from functools import partial

from starlette.testclient import TestClient

TIME_WORD = "<time>"
UTC_SECOND = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00")
ISO_TIME_KEYS = ("created_at", "updated_at")
EPOCH_MS_KEYS = ("timestamp_ms", "last_seen_ms", "last_used_ms", "paused_until_ms")
EPOCH_MS_DIGITS = 13

TimeCheck = Callable[[str | None, object], bool]


def is_record_time(key: str | None, value: object) -> bool:
    return key in ISO_TIME_KEYS and isinstance(value, str) and UTC_SECOND.fullmatch(value) is not None


def is_time_value(key: str | None, value: object, days: set[str]) -> bool:
    if key == "day":
        return isinstance(value, str) and value in days
    if is_record_time(key, value):
        return True
    return key in EPOCH_MS_KEYS and type(value) is int and len(str(value)) == EPOCH_MS_DIGITS


def masked(value: object, is_time: TimeCheck, key: str | None = None) -> object:
    if isinstance(value, dict):
        return {name: masked(item, is_time, name) for name, item in value.items()}
    if isinstance(value, list):
        return [masked(item, is_time) for item in value]
    return TIME_WORD if is_time(key, value) else value


def observe(client: TestClient, method: str, url: str, options: dict, days: set[str]) -> dict:
    response = client.request(method, url, follow_redirects=False, **options)
    is_json = response.headers.get("content-type", "").startswith("application/json")
    body = response.json() if is_json else response.text
    return {"status": response.status_code, "body": masked(body, partial(is_time_value, days=days))}
