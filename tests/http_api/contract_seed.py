from datetime import UTC, datetime, timedelta, timezone

NOON_IN_MINUTES = 12 * 60
PAST_DAYS = (4, 3, 2)


class NoonClock:
    def __init__(self, now: datetime | None = None) -> None:
        now = now or datetime.now(UTC)
        self.offset_minutes = NOON_IN_MINUTES - (now.hour * 60 + now.minute)
        local_now = now.astimezone(timezone(timedelta(minutes=self.offset_minutes)))
        self.midnight = local_now.replace(hour=0, minute=0, second=0, microsecond=0)

    def at(self, hour: int, minute: int = 0, days_ago: int = 0) -> int:
        moment = self.midnight - timedelta(days=days_ago) + timedelta(hours=hour, minutes=minute)
        return int(moment.timestamp() * 1000)

    def day(self, days_ago: int = 0) -> str:
        return (self.midnight - timedelta(days=days_ago)).date().isoformat()

    def day_of(self, timestamp_ms: int) -> str:
        return datetime.fromtimestamp(timestamp_ms / 1000, tz=self.midnight.tzinfo).date().isoformat()

    def seeded_days(self) -> set[str]:
        return {self.day(days_ago) for days_ago in range(-1, 6)}


def event(event_id: str, kind: str, timestamp_ms: int, payload: dict, **fields: str) -> dict:
    return {"event_id": event_id, "kind": kind, "timestamp_ms": timestamp_ms, "payload": payload, **fields}


def voice_turn(event_id: str, timestamp_ms: int, user_text: str, assistant_text: str, **fields: str) -> dict:
    payload = {"user_text": user_text, "assistant_text": assistant_text}
    return event(event_id, "voice_turn", timestamp_ms, payload, device_id="manent-ring", **fields)


def visit(event_id: str, timestamp_ms: int, **payload: object) -> dict:
    return event(event_id, "place_visit", timestamp_ms, payload, device_id="phone")


def seeded_events(clock: NoonClock) -> list[dict]:
    nights = [visit(f"night-{days}", clock.at(23, days_ago=days), wifi_ssid="CasaNet") for days in PAST_DAYS]
    office = [visit(f"gps-{days}", clock.at(10, days_ago=days), latitude=45.07, longitude=7.68) for days in PAST_DAYS]
    return [
        voice_turn("turn-morning", clock.at(9), "Devo fare la spesa", "Va bene, è in lista.", place="Coop"),
        voice_turn("turn-recent", clock.at(11, 50), "Aggiungi il latte alla spesa", "Fatto."),
        voice_turn("turn-lights", clock.at(11, 55), "Accendi la luce in salotto", "Ho acceso la luce."),
        event("dismiss-text", "dismissal", clock.at(11, 56), {"text": "Non chiedere più della palestra"}),
        event("dismiss-domain", "dismissal", clock.at(11, 57), {"domain": "Fitness"}),
        event("feedback-1", "feedback", clock.at(11, 58), {"note": "ok"}, device_id="pc", device_kind="desktop"),
        visit("coop-visit", clock.at(8, 30), latitude="43.8", longitude="11.2"),
        *nights,
        *office,
    ]
