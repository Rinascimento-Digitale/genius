from datetime import UTC, datetime

import pytest
from contract_seed import voice_turn
from starlette.testclient import TestClient

DAY = "2001-02-03"


class RecordingOmnesis:
    enabled = True

    def __init__(self) -> None:
        self.pushed_days: list[str] = []

    def push_daily_summary(self, day: str, summary: str) -> bool:
        self.pushed_days.append(day)
        return True


@pytest.fixture
def omnesis() -> RecordingOmnesis:
    return RecordingOmnesis()


@pytest.mark.parametrize(
    ("choice", "pushed_days"),
    [({}, [DAY]), ({"push_to_omnesis": False}, [])],
    ids=["default", "refused"],
)
def test_distill_pushes_to_omnesis_unless_refused(
    client: TestClient, omnesis: RecordingOmnesis, choice: dict, pushed_days: list[str]
):
    moment = int(datetime(2001, 2, 3, 12, tzinfo=UTC).timestamp() * 1000)
    client.post("/genius/events", json=[voice_turn("turn-dated", moment, "Ciao", "Ciao.")])

    distilled = client.post("/genius/distill", json={"day": DAY, **choice}).json()

    assert omnesis.pushed_days == pushed_days
    assert distilled["synced_to_omnesis"] is bool(pushed_days)
