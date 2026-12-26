"""Live updates over WebSocket, and forwarding between two real servers."""

import asyncio
import contextlib
import socket
import threading
import time

import httpx
import pytest
import uvicorn
from starlette.websockets import WebSocketDisconnect

from webhook_inspector.app import create_app
from webhook_inspector.cli import Forwarder
from webhook_inspector.config import Settings
from webhook_inspector.hub import QUEUE_SIZE, Hub


def test_new_requests_are_pushed(inspector):
    with inspector.client.websocket_connect(f"/ws/{inspector.view_id}") as ws:
        assert ws.receive_json() == {"type": "ready"}
        inspector.client.post(f"{inspector.hook}/live", json={})
        message = ws.receive_json()
        assert message["type"] == "request"
        assert message["request"] == inspector.list()[0]
        inspector.client.delete(f"{inspector.api}/requests")
        assert ws.receive_json() == {"type": "cleared"}
        inspector.client.delete(inspector.api)
        assert ws.receive_json() == {"type": "deleted"}
    assert inspector.client.get(inspector.view).status_code == 404


def test_unknown_inspector_is_closed(client):
    with client.websocket_connect("/ws/nope") as ws, pytest.raises(WebSocketDisconnect) as closed:
        ws.receive_json()
    assert closed.value.code == 4404


def test_slow_client_is_told_to_reconnect():
    hub = Hub()
    with hub.subscribe(1) as queue:
        for n in range(QUEUE_SIZE + 1):
            hub.publish(1, {"n": n})
        assert queue.get_nowait() is None
    assert not hub._subscribers


@contextlib.contextmanager
def running(db_path, port=0):
    """A real server in a thread. Yields its base URL."""
    config = uvicorn.Config(create_app(Settings(db_path=str(db_path))), log_level="error")
    server = uvicorn.Server(config)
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


async def eventually(check, timeout=8):
    deadline = time.monotonic() + timeout
    while not (result := await check()):
        assert time.monotonic() < deadline, "timed out"
        await asyncio.sleep(0.05)
    return result


def test_forwarding_repeats_requests_exactly_and_survives_a_restart(tmp_path):
    """The target is a second inspector, so it shows what a local app would receive."""

    async def scenario(target):
        with running(tmp_path / "source.db") as source:
            port = int(source.rsplit(":", 1)[1])
            forwarder = Forwarder("http://x/b/x", "http://x")
            http = forwarder.source
            a = (await http.post(f"{source}/api/bins")).json()
            b = (await http.post(f"{target}/api/bins")).json()
            await forwarder.close()
            forwarder = Forwarder(a["view_url"], b["hook_url"])
            http = forwarder.source
            received = Forwarder(b["view_url"], "http://unused")
            await http.post(a["hook_url"] + "/before", content=b"old")

            follower = asyncio.create_task(forwarder.follow())
            await asyncio.sleep(0.5)
            raw = bytes(range(256))
            await http.post(
                a["hook_url"] + "/a%2Fb?x=%20", content=raw, headers={"X-Signature": "abc"}
            )
            [first] = await eventually(received.list)

        # The source is down now. Bring it back on the same port and send at once.
        with running(tmp_path / "source.db", port):
            await http.post(a["hook_url"] + "/after-restart")

            async def two():
                found = await received.list()
                return found if len(found) == 2 else None

            second, _ = await eventually(two)
            detail = (await http.get(f"{received.api}/{first['id']}")).json()
            body = (await http.get(f"{received.api}/{first['id']}/body")).content
            follower.cancel()
            await asyncio.gather(follower, return_exceptions=True)
            await forwarder.close()
            await received.close()
        return first, second, detail, body

    with running(tmp_path / "target.db") as target:
        first, second, detail, body = asyncio.run(scenario(target))
    assert (first["path"], first["query"]) == ("/a%2Fb", "x=%20")
    assert body == bytes(range(256))
    assert ["x-signature", "abc"] in [[k.lower(), v] for k, v in detail["headers"]]
    assert second["path"] == "/after-restart"


@pytest.mark.parametrize(
    ("view_url", "target"),
    [("http://localhost:8000/h/abc", "http://localhost"), ("http://localhost/b/abc", "localhost")],
)
def test_forwarder_rejects_wrong_urls(view_url, target):
    with pytest.raises(ValueError, match="should look like"):
        Forwarder(view_url, target)


def test_a_request_is_not_skipped_when_the_source_dies_while_reading_it(tmp_path, monkeypatch):
    """The live message arrives, then the server is gone before the body could be fetched."""

    async def scenario(source):
        forwarder = Forwarder("http://x/b/x", "http://x")
        a = (await forwarder.source.post(f"{source}/api/bins")).json()
        await forwarder.close()
        forwarder = Forwarder(a["view_url"], "http://unused")
        forwarded, failures = [], [httpx.ConnectError("gone")]

        async def forward(request_id):
            if failures:
                raise failures.pop()
            forwarded.append(request_id)

        monkeypatch.setattr(forwarder, "forward", forward)
        follower = asyncio.create_task(forwarder.follow())
        await asyncio.sleep(0.5)
        await forwarder.source.post(a["hook_url"])

        async def arrived():
            return forwarded

        await eventually(arrived)
        follower.cancel()
        await asyncio.gather(follower, return_exceptions=True)
        await forwarder.close()
        return forwarded

    with running(tmp_path / "source.db") as source:
        assert len(asyncio.run(scenario(source))) == 1
