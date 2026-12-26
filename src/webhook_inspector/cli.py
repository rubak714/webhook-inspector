"""Command line: run the server, or forward captured webhooks to a local app."""

import argparse
import asyncio
import json
import logging
import re
import sys
from urllib.parse import urlsplit

import httpx
import uvicorn
import websockets

# Hop-by-hop headers, plus the ones httpx must set for the new target.
DROPPED_HEADERS = {
    "host", "content-length", "connection", "keep-alive", "transfer-encoding",
    "te", "trailer", "upgrade", "expect", "proxy-authorization", "proxy-connection",
}  # fmt: skip


class HideViewIds(logging.Filter):
    """Shorten inspector IDs in the log: whoever knows one can read the requests."""

    ID_IN_PATH = re.compile(r"(/(?:b|ws|api/bins)/[\w-]{4})[\w-]+")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                self.ID_IN_PATH.sub(r"\1...", arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        return True


class Forwarder:
    """Repeats captured requests, byte for byte, against another base URL."""

    def __init__(self, view_url: str, target: str):
        parts = urlsplit(view_url)
        root, marker, view_id = parts.path.rstrip("/").rpartition("/b/")
        if parts.scheme not in ("http", "https") or not marker or not view_id:
            raise ValueError("the inspector URL should look like http://localhost:8000/b/...")
        if urlsplit(target).scheme not in ("http", "https"):
            raise ValueError("--to should look like http://localhost:3000/webhooks")
        self.api = f"{parts.scheme}://{parts.netloc}{root}/api/bins/{view_id}/requests"
        ws_scheme = "wss" if parts.scheme == "https" else "ws"
        self.ws = f"{ws_scheme}://{parts.netloc}{root}/ws/{view_id}"
        self.target = target.rstrip("/")
        self.source = httpx.AsyncClient(timeout=30)
        self.sink = httpx.AsyncClient(timeout=30, trust_env=False)

    async def close(self) -> None:
        await self.source.aclose()
        await self.sink.aclose()

    async def list(self, **params: int) -> list[dict]:
        response = await self.source.get(self.api, params=params)
        response.raise_for_status()
        return response.json()

    async def forward(self, request_id: int) -> int | None:
        """Send one request on. Returns the status, or None if it could not be sent."""
        detail = await self.source.get(f"{self.api}/{request_id}")
        body = await self.source.get(f"{self.api}/{request_id}/body")
        if 404 in (detail.status_code, body.status_code):
            print(f"#{request_id}  gone from the inspector, skipped")
            return None
        detail.raise_for_status()
        body.raise_for_status()
        data = detail.json()
        url = self.target + data["path"] + (f"?{data['query']}" if data["query"] else "")
        # Building the Request directly stops httpx adding its own default headers.
        request = httpx.Request(
            data["method"],
            url,
            headers=[
                (k.encode("latin-1"), v.encode("latin-1"))
                for k, v in data["headers"]
                if k.lower() not in DROPPED_HEADERS
            ],
            content=body.content,
        )
        label = f"#{request_id}  {data['method']} {data['path'] or '/'}"
        try:
            response = await self.sink.send(request)
        except httpx.HTTPError as error:
            print(f"{label}  -> failed: {error or type(error).__name__}")
            return None
        print(f"{label}  -> {response.status_code}")
        return response.status_code

    async def follow(self) -> None:
        """Forward new requests as they arrive, catching up after a dropped connection."""
        newest = await self.list(limit=1)
        last = newest[0]["id"] if newest else 0
        async for socket in websockets.connect(self.ws):
            try:
                async for raw in socket:
                    message = json.loads(raw)
                    if message["type"] == "deleted":
                        print("The inspector was deleted.")
                        return
                    if message["type"] == "ready":
                        while missed := await self.list(after=last, limit=200):
                            for item in missed:
                                await self.forward(item["id"])
                                last = item["id"]
                        print(f"Forwarding to {self.target}. Press Ctrl+C to stop.")
                    elif message["type"] == "request" and message["request"]["id"] > last:
                        # Only then: if the server dies meanwhile, catching up starts here again.
                        await self.forward(message["request"]["id"])
                        last = message["request"]["id"]
            except (websockets.ConnectionClosed, httpx.TransportError):
                pass
            if socket.close_code == 4404:
                raise ValueError("no such inspector, it may have expired")
            print("Connection lost, reconnecting...")
            await asyncio.sleep(1)


async def _forward(args: argparse.Namespace) -> int:
    forwarder = Forwarder(args.view_url, args.to)
    try:
        if args.id is not None:
            return 0 if await forwarder.forward(args.id) is not None else 1
        await forwarder.follow()
        return 0
    finally:
        await forwarder.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="webhook-inspector")
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="run the web app")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    new = commands.add_parser("new", help="create an inspector and print its URLs")
    new.add_argument("--server", default="http://localhost:8000")

    forward = commands.add_parser("forward", help="send captured webhooks to a local app")
    forward.add_argument("view_url", help="the inspector page URL")
    forward.add_argument("--to", required=True, help="base URL, e.g. http://localhost:3000/hooks")
    forward.add_argument("--id", type=int, help="replay this one request, then exit")

    args = parser.parse_args(argv)
    if args.command == "serve":
        for name in ("uvicorn.access", "uvicorn.error"):
            logging.getLogger(name).addFilter(HideViewIds())
        uvicorn.run(
            "webhook_inspector.app:create_app", factory=True, host=args.host, port=args.port
        )
        return 0
    sys.stdout.reconfigure(line_buffering=True)
    try:
        if args.command == "new":
            response = httpx.post(f"{args.server.rstrip('/')}/api/bins")
            response.raise_for_status()
            print(f"send to  {response.json()['hook_url']}")
            print(f"read at  {response.json()['view_url']}")
            return 0
        return asyncio.run(_forward(args))
    except KeyboardInterrupt:
        return 0
    except (ValueError, httpx.HTTPError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
