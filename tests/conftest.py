import pytest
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
