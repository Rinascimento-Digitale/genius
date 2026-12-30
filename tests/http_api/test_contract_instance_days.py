from datetime import UTC, datetime, timedelta, timezone

from contract_seed import voice_turn
from starlette.testclient import TestClient

LARGEST_OFFSET = 840


def offset_on_another_date() -> int:
    return LARGEST_OFFSET if datetime.now(UTC).hour >= 10 else -LARGEST_OFFSET


def local_day(offset_minutes: int) -> str:
    return datetime.now(timezone(timedelta(minutes=offset_minutes))).date().isoformat()


def ingest(client: TestClient, offset_minutes: int, moment: datetime) -> None:
    turn = voice_turn("turn-dated", int(moment.timestamp() * 1000), "Ciao", "Ciao.")
    client.post("/genius/events", json={"tz_offset_minutes": offset_minutes, "events": [turn]})


def test_an_event_belongs_to_the_day_of_the_caller(client: TestClient):
    ingest(client, 60, datetime(2001, 2, 3, 23, 30, tzinfo=UTC))

    forgotten = client.delete("/genius/privacy/forget", params={"day": "2001-02-04"}).json()

    assert forgotten == {"day": "2001-02-04", "deleted_events": 1}


def test_context_and_forget_without_a_day_take_the_day_of_the_caller(client: TestClient):
    offset = offset_on_another_date()
    days = {local_day(offset)}
    ingest(client, offset, datetime.now(UTC))

    context = client.get("/genius/context", params={"tz_offset_minutes": offset}).json()
    forgotten = client.delete("/genius/privacy/forget", params={"tz_offset_minutes": offset}).json()

    days.add(local_day(offset))
    assert context["day"] in days
    assert forgotten["day"] in days
    assert forgotten["deleted_events"] == 1


def test_distill_without_a_day_takes_the_day_of_the_caller(client: TestClient):
    offset = offset_on_another_date()
    days = {local_day(offset)}
    ingest(client, offset, datetime.now(UTC))

    distilled = client.post("/genius/distill", json={"tz_offset_minutes": offset}).json()

    days.add(local_day(offset))
    assert distilled["day"] in days
    assert distilled["turns_distilled"] == 1
