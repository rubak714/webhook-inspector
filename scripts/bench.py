"""Measure capture speed and live-update delay against a running server.

uv run webhook-inspector serve
uv run python scripts/bench.py http://127.0.0.1:8000
"""

import argparse
import asyncio
import json
import statistics
import time

import httpx
import websockets

BODY = json.dumps({"event": "order.paid", "items": ["x" * 40] * 20}).encode()


def report(name: str, seconds: list[float]) -> None:
    cuts = statistics.quantiles(seconds, n=100)
    print(f"{name}: median {cuts[49] * 1000:.1f} ms, p95 {cuts[94] * 1000:.1f} ms")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("server")
    parser.add_argument("--requests", type=int, default=5000)
    parser.add_argument("--senders", type=int, default=20)
    args = parser.parse_args()

    sent: dict[str, float] = {}
    answered: list[float] = []
    seen: dict[str, float] = {}

    async with httpx.AsyncClient(trust_env=False, timeout=30) as client:
        bin_ = (await client.post(f"{args.server}/api/bins")).json()
        ws_url = bin_["view_url"].replace("http", "ws", 1).replace("/b/", "/ws/")

        async def watch(socket) -> None:
            async for raw in socket:
                message = json.loads(raw)
                if message["type"] == "request":
                    seen[message["request"]["path"]] = time.perf_counter()
                    if len(seen) == args.requests:
                        return

        async def send(numbers) -> None:
            for n in numbers:
                path = f"/{n}"
                sent[path] = time.perf_counter()
                response = await client.post(bin_["hook_url"] + path, content=BODY)
                response.raise_for_status()
                answered.append(time.perf_counter() - sent[path])

        async with websockets.connect(ws_url, proxy=None) as socket:
            watcher = asyncio.create_task(watch(socket))
            started = time.perf_counter()
            numbers = iter(range(args.requests))
            await asyncio.gather(*(send(numbers) for _ in range(args.senders)))
            elapsed = time.perf_counter() - started
            await asyncio.wait_for(watcher, 30)
        await client.delete(f"{args.server}/api/bins/{ws_url.rsplit('/', 1)[1]}")

    print(f"{args.requests} requests of {len(BODY)} bytes from {args.senders} senders")
    print(f"{args.requests / elapsed:.0f} requests per second, {len(seen)} pushed live")
    report("Answer to sender", answered)
    report("Send to live update", [seen[path] - sent[path] for path in sent])


if __name__ == "__main__":
    asyncio.run(main())
