import os
import socket
import sys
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

    def resolve(host: object, *_args: object, **_kwargs: object) -> None:
        refuse(host)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect)
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    yield
    assert attempts == [], "the application tried to open a connection"


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, refused_connections: None) -> Iterator[TestClient]:
    for name in [name for name in os.environ if name.startswith(ISOLATED_ENVIRONMENT_PREFIXES)]:
        monkeypatch.delenv(name)
    with TestClient(create_app(db_path=tmp_path / "contract.db")) as test_client:
        yield test_client
