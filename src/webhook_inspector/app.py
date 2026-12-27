"""The web app: capture route, JSON API, live WebSocket and the two pages."""

import asyncio
import base64
import contextlib
import json
import secrets
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Annotated, Literal

import anyio
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, WebSocket
from fastapi import Path as PathParam
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.requests import ClientDisconnect
from starlette.websockets import WebSocketDisconnect

from . import __version__
from .bodies import describe_body, unpack
from .config import Settings
from .curl import to_curl
from .hub import Hub
from .overview import overview
from .services import delivery_id, recognise
from .signatures import detect_provider, verify
from .store import Bin, Captured, Store

STATIC = Path(__file__).parent / "static"
METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]
PURGE_INTERVAL_SECONDS = 3600
SQLITE_MAX_INT = 2**63 - 1

PAGE_HEADERS = {
    # No inline script and no other origins: a second line of defence behind textContent.
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:;"
        " connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",  # the page URL is itself a secret
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-cache",
}

RequestId = Annotated[int, PathParam(ge=1, le=SQLITE_MAX_INT)]
Cursor = Annotated[int | None, Query(ge=0, le=SQLITE_MAX_INT)]


class ResponseRule(BaseModel):
    """What the hook URL answers. Types a browser could run as a page are not offered."""

    status: int = Field(200, ge=200, le=599)
    content_type: Literal["application/json", "text/plain"] = "application/json"
    body: str = Field("", max_length=10_000)
    delay_seconds: float = Field(0, ge=0, le=30)


class VerifyInput(BaseModel):
    provider: Literal["github", "stripe", "slack", "shopify", "standard"]
    secret: str = Field(min_length=1, max_length=1000)


def summary(request: Captured) -> dict:
    service, event = recognise(request)
    return {
        "id": request.id,
        "received_at": request.received_at,
        "method": request.method,
        "path": request.path,
        "query": request.query,
        "client": request.client,
        "size": request.size,
        "content_type": request.header("content-type"),
        "service": service,
        "event": event,
        "attempt": request.attempt,
    }


async def read_body(request: Request, limit: int) -> bytes:
    """Read raw bytes, stopping as soon as the limit is passed."""
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise HTTPException(413, f"Body is larger than {limit} bytes")
        chunks.append(chunk)
    return b"".join(chunks)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    store = Store(settings.db_path, settings.max_requests_per_bin)
    hub = Hub()
    capture_order = asyncio.Lock()
    basic = HTTPBasic(auto_error=False)

    async def purge_forever() -> None:
        while True:
            await run_in_threadpool(store.purge_unused, settings.retention_days * 86400)
            await asyncio.sleep(PURGE_INTERVAL_SECONDS)

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        purger = asyncio.create_task(purge_forever())
        yield
        purger.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await purger
        store.close()

    app = FastAPI(title="Webhook Inspector", version=__version__, lifespan=lifespan)

    def base_url(request: Request) -> str:
        return (settings.public_url or str(request.base_url)).rstrip("/")

    def may_create(given: Annotated[HTTPBasicCredentials | None, Depends(basic)]) -> None:
        """Ask for the password, if there is one. The user name does not matter."""
        if settings.password is None:
            return
        sent = given.password if given else ""
        if not secrets.compare_digest(sent.encode(), settings.password.encode()):
            raise HTTPException(401, "Password needed", {"WWW-Authenticate": "Basic"})

    def bin_json(bin_: Bin, request: Request) -> dict:
        base = base_url(request)
        return {
            "hook_url": f"{base}/h/{bin_.hook_id}",
            "view_url": f"{base}/b/{bin_.view_id}",
            "response": ResponseRule(
                status=bin_.response_status,
                content_type=bin_.response_type,
                body=bin_.response_body,
                delay_seconds=bin_.response_delay,
            ).model_dump(),
        }

    def viewed_bin(view_id: str) -> Bin:
        bin_ = store.bin_by_view(view_id)
        if bin_ is None:
            raise HTTPException(404, "No such inspector. It may have expired.")
        return bin_

    ViewedBin = Annotated[Bin, Depends(viewed_bin)]

    def stored_request(bin_: ViewedBin, request_id: RequestId) -> Captured:
        captured = store.get_request(bin_.id, request_id)
        if captured is None:
            raise HTTPException(404, "No such request. It may have been cleared.")
        return captured

    StoredRequest = Annotated[Captured, Depends(stored_request)]

    # Capture

    @app.api_route("/h/{hook_id}", methods=METHODS, include_in_schema=False)
    @app.api_route("/h/{hook_id}/{path:path}", methods=METHODS, include_in_schema=False)
    async def capture(hook_id: str, request: Request) -> Response:
        bin_ = await run_in_threadpool(store.bin_by_hook, hook_id)
        if bin_ is None:
            raise HTTPException(404, "Unknown hook URL")
        try:
            body = await read_body(request, settings.max_body_bytes)
        except ClientDisconnect:
            return Response(status_code=400)
        # raw_path keeps percent-encoding exactly as sent.
        _, _, sub_path = request.scope["raw_path"].partition(f"/h/{hook_id}".encode())
        headers = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in request.headers.raw]
        # The lock makes publishing follow id order, so a client that has seen
        # request N can catch up with "everything after N" and miss nothing.
        async with capture_order:
            captured = await run_in_threadpool(
                store.add_request,
                bin_.id,
                method=request.method,
                path=sub_path.decode("latin-1"),
                query=request.scope["query_string"].decode("latin-1"),
                headers=[
                    (k.decode("latin-1"), v.decode("latin-1")) for k, v in request.headers.raw
                ],
                client=request.client.host if request.client else "",
                body=body,
                delivery_id=delivery_id(headers, body),
            )
            if captured is None:
                raise HTTPException(404, "Unknown hook URL")
            hub.publish(bin_.id, {"type": "request", "request": summary(captured)})
        if bin_.response_delay:
            await asyncio.sleep(bin_.response_delay)
        has_body = bin_.response_status not in (204, 205, 304)
        return Response(
            bin_.response_body if has_body else None,
            status_code=bin_.response_status,
            media_type=bin_.response_type if has_body else None,
            headers={"X-Content-Type-Options": "nosniff"},
        )

    # API

    @app.post("/api/bins", status_code=201, dependencies=[Depends(may_create)])
    def create_bin(request: Request) -> dict:
        return bin_json(store.create_bin(), request)

    @app.get("/api/bins/{view_id}")
    def get_bin(bin_: ViewedBin, request: Request) -> dict:
        return bin_json(bin_, request)

    @app.delete("/api/bins/{view_id}", status_code=204)
    async def delete_bin(bin_: ViewedBin) -> None:
        await run_in_threadpool(store.delete_bin, bin_.id)
        hub.publish(bin_.id, {"type": "deleted"})

    @app.put("/api/bins/{view_id}/response")
    def set_response(bin_: ViewedBin, rule: ResponseRule) -> ResponseRule:
        store.set_response(bin_.id, rule.status, rule.content_type, rule.body, rule.delay_seconds)
        return rule

    @app.get("/api/bins/{view_id}/requests")
    def list_requests(
        bin_: ViewedBin,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
        before: Cursor = None,
        after: Cursor = None,
    ) -> list[dict]:
        found = store.list_requests(bin_.id, limit=limit, before=before, after=after)
        return [summary(r) for r in found]

    @app.get("/api/bins/{view_id}/overview")
    def get_overview(bin_: ViewedBin) -> dict:
        return overview(store.list_requests(bin_.id, limit=settings.max_requests_per_bin))

    @app.get("/api/bins/{view_id}/export")
    def export(bin_: ViewedBin) -> StreamingResponse:
        """Everything in one file. Bodies are base64, so no byte is lost."""

        def parts() -> Iterator[str]:
            # One at a time: 500 requests of 1 MB should not sit in memory together.
            separator = "["
            for request_id in store.request_ids(bin_.id):
                captured = store.get_request(bin_.id, request_id)
                if captured is None:
                    continue  # cleared while the download was running
                item = {
                    **summary(captured),
                    "headers": captured.headers,
                    "body_base64": base64.b64encode(captured.body).decode(),
                }
                yield separator + json.dumps(item)
                separator = ",\n"
            yield "[]" if separator == "[" else "]"

        return StreamingResponse(
            parts(),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="webhooks.json"'},
        )

    @app.delete("/api/bins/{view_id}/requests")
    async def clear_requests(bin_: ViewedBin) -> dict:
        deleted = await run_in_threadpool(store.clear_requests, bin_.id)
        hub.publish(bin_.id, {"type": "cleared"})
        return {"deleted": deleted}

    @app.get("/api/bins/{view_id}/requests/{request_id}")
    def get_request(bin_: ViewedBin, captured: StoredRequest, request: Request) -> JSONResponse:
        readable = unpack(captured.body, captured.header("content-encoding"))
        return JSONResponse(
            {
                **summary(captured),
                "headers": captured.headers,
                "body": describe_body(readable, captured.header("content-type")),
                "unpacked": readable is not captured.body,
                "curl": to_curl(captured, f"{base_url(request)}/h/{bin_.hook_id}"),
                "signature_provider": detect_provider(captured),
            }
        )

    @app.get("/api/bins/{view_id}/requests/{request_id}/body")
    def get_body(captured: StoredRequest) -> Response:
        """The exact bytes received, always as a download so a browser never renders them."""
        return Response(
            captured.body,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="request-{captured.id}.bin"',
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.post("/api/bins/{view_id}/requests/{request_id}/verify")
    def verify_signature(captured: StoredRequest, data: VerifyInput) -> dict:
        """Check a signature. The secret is used once and never stored."""
        verdict = verify(captured, data.provider, data.secret)
        return {"valid": verdict.valid, "provider": verdict.provider, "reason": verdict.reason}

    @app.websocket("/ws/{view_id}")
    async def live(websocket: WebSocket, view_id: str) -> None:
        bin_ = await run_in_threadpool(store.bin_by_view, view_id)
        await websocket.accept()
        if bin_ is None:
            await websocket.close(4404, "No such inspector")
            return

        async def send(queue: asyncio.Queue) -> None:
            # Either error means the client left mid-send; the loop below then ends too.
            with contextlib.suppress(WebSocketDisconnect, RuntimeError):
                while (message := await queue.get()) is not None:
                    await websocket.send_json(message)
                await websocket.close(4408, "Too slow, reconnect")

        with hub.subscribe(bin_.id) as queue:
            # Sent after subscribing, so anything stored before this is in the list API.
            await websocket.send_json({"type": "ready"})
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(send, queue)
                while (await websocket.receive())["type"] != "websocket.disconnect":
                    pass
                tasks.cancel_scope.cancel()

    # Pages

    @app.get("/", include_in_schema=False, dependencies=[Depends(may_create)])
    def home() -> FileResponse:
        return FileResponse(STATIC / "home.html", headers=PAGE_HEADERS)

    @app.get("/b/{view_id}", include_in_schema=False)
    def inspector(view_id: str) -> FileResponse:
        found = store.bin_by_view(view_id) is not None
        page, status = ("inspector.html", 200) if found else ("missing.html", 404)
        return FileResponse(STATIC / page, status_code=status, headers=PAGE_HEADERS)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
