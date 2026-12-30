import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import NamedTuple

import pytest
from contract_seed import NoonClock, seeded_events
from contract_valid_requests import valid_requests
from starlette.testclient import TestClient

MINUTE_MS = 60_000
RECORD_TIME_KEYS = ("created_at", "updated_at")
CONTEXT_WITH_TURNS = tuple(f"GET /genius/context by {source}" for source in ("place", "coordinates", "wifi"))
REQUESTS_OF_TODAY = (
    *CONTEXT_WITH_TURNS,
    "GET /genius/context while paused",
    "POST /genius/distill",
    "DELETE /genius/privacy/forget today",
)


class Replay(NamedTuple):
    clock: NoonClock
    bodies: dict[str, dict]
    started: str
    finished: str


def now_ms() -> int:
    return int(time.time() * 1000)


def utc_second() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def values_of(value: object, keys: tuple[str, ...]) -> Iterator[object]:
    if isinstance(value, list):
        for item in value:
            yield from values_of(item, keys)
    if not isinstance(value, dict):
        return
    for name, item in value.items():
        if name in keys:
            yield item
        yield from values_of(item, keys)


@pytest.fixture
def replay(client: TestClient) -> Replay:
    clock = NoonClock()
    started = utc_second()
    bodies = {
        name: client.request(method, url, **options).json() for name, method, url, options in valid_requests(clock)
    }
    return Replay(clock, bodies, started, utc_second())


@pytest.mark.parametrize(
    ("options", "minutes"),
    [({"json": {"minutes": 30}}, 30), ({}, 120), ({"json": {"minutes": 0}}, 0)],
    ids=["asked", "default", "resume"],
)
def test_pause_lasts_the_requested_minutes(client: TestClient, options: dict, minutes: int):
    before = now_ms()

    paused_until = client.post("/genius/privacy/pause", **options).json()["paused_until_ms"]

    assert before <= paused_until - minutes * MINUTE_MS <= now_ms()


def test_days_are_the_day_of_the_instance(replay: Replay):
    reported = {name: body["day"] for name, body in replay.bodies.items() if "day" in body}
    export = replay.bodies["GET /genius/export"]

    assert reported == {
        **dict.fromkeys(REQUESTS_OF_TODAY, replay.clock.day()),
        "DELETE /genius/privacy/forget a day": "2001-02-03",
    }
    assert [summary["day"] for summary in export["daily_summaries"]] == [replay.clock.day()]
    assert {event["event_id"]: event["day"] for event in export["events"]} == {
        event["event_id"]: replay.clock.day_of(event["timestamp_ms"]) for event in seeded_events(replay.clock)
    }


def test_seeded_timestamps_come_back_unchanged(replay: Replay):
    at = replay.clock.at
    export = replay.bodies["GET /genius/export"]

    assert {event["event_id"]: event["timestamp_ms"] for event in export["events"]} == {
        event["event_id"]: event["timestamp_ms"] for event in seeded_events(replay.clock)
    }
    for name in CONTEXT_WITH_TURNS:
        assert [turn["timestamp_ms"] for turn in replay.bodies[name]["recent_turns"]] == [at(11, 50), at(11, 55)]
        assert replay.bodies[name]["devices"] == export["devices"]
    assert {device["device_id"]: device["last_seen_ms"] for device in export["devices"]} == {
        "manent-ring": at(11, 55),
        "unknown": at(11, 57),
        "pc": at(11, 58),
        "phone": at(8, 30),
    }
    assert {item["domain"]: item["last_used_ms"] for item in export["capabilities"]} == {
        "shopping": at(11, 50),
        "home": at(11, 55),
    }


def test_record_times_are_the_time_of_the_request(replay: Replay):
    stamps = list(values_of(replay.bodies, RECORD_TIME_KEYS))

    assert stamps
    assert all(replay.started <= stamp <= replay.finished for stamp in stamps)
