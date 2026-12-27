import contextlib
import socket
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

from webhook_inspector.app import create_app
from webhook_inspector.config import Settings


class Inspector:
    """One bin, with short helpers for its URLs."""

    def __init__(self, client: TestClient):
        self.client = client
        data = client.post("/api/bins").json()
        self.hook = data["hook_url"].removeprefix("http://testserver")
        self.view = data["view_url"].removeprefix("http://testserver")
        self.view_id = self.view.removeprefix("/b/")
        self.api = f"/api/bins/{self.view_id}"

    def list(self, **params) -> list[dict]:
        return self.client.get(f"{self.api}/requests", params=params).json()

    def latest(self) -> dict:
        return self.client.get(f"{self.api}/requests/{self.list()[0]['id']}").json()

    def latest_body(self) -> bytes:
        return self.client.get(f"{self.api}/requests/{self.list()[0]['id']}/body").content


@contextlib.contextmanager
def running(db_path, port=0, **settings):
    """A real server in a thread. Yields its base URL."""
    app = create_app(Settings(db_path=str(db_path), **settings))
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    listener = socket.create_server(("127.0.0.1", port))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]})
    thread.start()
    while not server.started:
        time.sleep(0.01)
    try:
        yield f"http://127.0.0.1:{listener.getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join()


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        db_path=str(tmp_path / "test.db"), max_body_bytes=10_000, max_requests_per_bin=5
    )
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def inspector(client):
    return Inspector(client)
