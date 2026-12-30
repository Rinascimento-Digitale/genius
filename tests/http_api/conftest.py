import os
import socket
import sys
from asyncio.proactor_events import BaseProactorEventLoop
from collections.abc import Iterator
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from genius.api import create_app

ISOLATED_ENVIRONMENT_PREFIXES = ("GENIUS_", "OMNESIS_")
SOCKETPAIR_FUNCTIONS = ("socketpair", "_fallback_socketpair")


@pytest.fixture
def refused_connections(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    attempts: list[object] = []
    real_connect = socket.socket.connect

    def refuse(target: object) -> None:
        attempts.append(target)
        raise OSError(f"network is disabled in this test: {target!r}")

    def connect(sock: socket.socket, address: object) -> None:
        if sys._getframe(1).f_code.co_name not in SOCKETPAIR_FUNCTIONS:
            refuse(address)
        real_connect(sock, address)

    def send_datagram(_sock: socket.socket, _data: bytes, *flags_and_address: object) -> None:
        refuse(flags_and_address[-1])

    async def connect_on_proactor(_loop: object, _sock: object, address: object) -> None:
        refuse(address)

    def resolve(host: object, *_args: object, **_kwargs: object) -> None:
        refuse(host)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect)
    monkeypatch.setattr(socket.socket, "sendto", send_datagram)
    monkeypatch.setattr(BaseProactorEventLoop, "sock_connect", connect_on_proactor)
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    yield
    assert attempts == [], "the application tried to open a connection"


@pytest.fixture
def omnesis() -> object:
    return None


@pytest.fixture
def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, refused_connections: None, omnesis: object
) -> Iterator[TestClient]:
    for name in [name for name in os.environ if name.startswith(ISOLATED_ENVIRONMENT_PREFIXES)]:
        monkeypatch.delenv(name)
    with TestClient(create_app(db_path=tmp_path / "contract.db", omnesis=omnesis)) as test_client:
        yield test_client
