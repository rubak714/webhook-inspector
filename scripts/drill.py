"""Break the inspector on purpose and measure what survives.

    uv run python scripts/drill.py            # print the results
    uv run python scripts/drill.py --write    # also update docs/results.md and the README

It starts its own servers on free ports with a temporary database, so it touches nothing else.
"""

import argparse
import asyncio
import gzip
import hashlib
import hmac
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from demo import requests as demo_requests

ROOT = Path(__file__).parent.parent
SENDERS = 20


class Server:
    """A real inspector process that can be killed without warning."""

    def __init__(self, folder: str, name: str):
        with socket.create_server(("127.0.0.1", 0)) as free:
            self.port = free.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self.env = {**os.environ, "WI_DB_PATH": str(Path(folder) / f"{name}.db")}
        self.process = None

    def start(self) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-m", "webhook_inspector", "serve", "--port", str(self.port)],
            env=self.env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(200):
            try:
                httpx.get(self.url, trust_env=False)
                return
            except httpx.TransportError:
                time.sleep(0.05)
        raise RuntimeError("the server did not start")

    def kill(self) -> None:
        self.process.kill()
        self.process.wait()


class Inspector:
    def __init__(self, server: Server):
        self.http = httpx.Client(trust_env=False, timeout=30)
        data = self.http.post(f"{server.url}/api/bins").json()
        self.hook, self.view = data["hook_url"], data["view_url"]
        self.api = self.view.replace("/b/", "/api/bins/")

    def paths(self) -> list[str]:
        """The path of every stored request, oldest first."""
        found, last = [], 0
        while page := self.http.get(
            f"{self.api}/requests", params={"after": last, "limit": 200}
        ).json():
            found += [request["path"] for request in page]
            last = page[-1]["id"]
        return found

    def newest(self) -> dict:
        request_id = self.http.get(f"{self.api}/requests", params={"limit": 1}).json()[0]["id"]
        return self.http.get(f"{self.api}/requests/{request_id}").json()


def kill_under_load(server: Server) -> tuple[str, str, bool]:
    """Pull the plug while twenty senders are busy. Whatever got an answer must still be there."""
    inspector = Inspector(server)

    async def scenario() -> tuple[list[str], int]:
        answered, unanswered = [], 0
        numbers = iter(range(450))  # below the limit of 500, so nothing is dropped on purpose

        async def sender(client: httpx.AsyncClient) -> None:
            nonlocal unanswered
            for number in numbers:
                try:
                    response = await client.post(f"{inspector.hook}/{number}", content=b"x" * 500)
                    response.raise_for_status()
                    answered.append(f"/{number}")
                    if len(answered) == 200:
                        server.process.kill()
                except httpx.TransportError:
                    unanswered += 1

        async with httpx.AsyncClient(trust_env=False, timeout=5) as client:
            await asyncio.gather(*(sender(client) for _ in range(SENDERS)))
        return answered, unanswered

    answered, unanswered = asyncio.run(scenario())
    server.process.wait()
    server.start()
    stored = set(inspector.paths())
    missing = [path for path in answered if path not in stored]
    result = f"{len(answered) - len(missing)} of {len(answered)} still there"
    return "Server killed while busy: answered messages", result, not missing and unanswered > 0


def forward_across_restart(server: Server, target: Server) -> tuple[str, str, bool]:
    """Kill the server while a forwarder is connected. It has to catch up, once and in order."""
    source, receiver = Inspector(server), Inspector(target)
    forwarder = subprocess.Popen(
        [sys.executable, "-m", "webhook_inspector", "forward", source.view, "--to", receiver.hook],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        for line in forwarder.stdout:
            if line.startswith("Forwarding to"):
                break
        sent = [f"/{number}" for number in range(60)]
        for number, path in enumerate(sent):
            if number == 30:
                server.kill()
                server.start()
            source.http.post(source.hook + path, content=os.urandom(300))
        deadline = time.monotonic() + 30
        while len(receiver.paths()) < len(sent) and time.monotonic() < deadline:
            time.sleep(0.1)
        time.sleep(0.5)  # time for a wrong second copy to show up
    finally:
        forwarder.kill()
    received = receiver.paths()
    result = f"{len(set(received) & set(sent))} of {len(sent)}, {len(received)} deliveries"
    return "Server killed while forwarding: messages passed on", result, received == sent


def hostile_bodies(server: Server) -> tuple[str, str, bool]:
    """Send things nobody should send. Each must be stored, and shown quickly."""
    inspector = Inspector(server)
    json_type = {"Content-Type": "application/json"}
    form_type = {"Content-Type": "multipart/form-data; boundary=x"}
    cases = [
        (b"[" * 1_000_000, json_type),
        (b"[" * 900 + b",".join([b"1"] * 490_000) + b"]" * 900, json_type),
        (b"9" * 1_000_000, json_type),
        (b'{"a":' * 900 + b"1" + b"}" * 900, json_type),
        (b'["\\ud800"]', json_type),
        (b"[NaN]", json_type),
        (b"\xff\xfe\x00", json_type),
        (b'{"id": "\\ud800"}', {"Stripe-Signature": "t=1"}),
        (gzip.compress(b"\0" * 100_000_000), {"Content-Encoding": "gzip"}),
        (b"not gzip", {"Content-Encoding": "gzip"}),
        (b"--x\r\nContent-Disposition: form-data; name=a\r\n\r\n1\r\n" * 18_000, form_type),
        (b"--x\r\nContent-Type: multipart/mixed; boundary=x\r\n\r\n" * 18_000, form_type),
        (b"&" * 1_000_000, {"Content-Type": "application/x-www-form-urlencoded"}),
        (b"<script>alert(1)</script>", {"Content-Type": "text/html"}),
    ]
    survived, times = 0, []
    for body, headers in cases:
        stored = inspector.http.post(inspector.hook, content=body, headers=headers)
        started = time.perf_counter()
        shown = inspector.newest()
        times.append(time.perf_counter() - started)
        survived += stored.status_code == 200 and shown["size"] == len(body)
    result = f"{survived} of {len(cases)}, slowest view {max(times):.2f} s"
    return "Dangerous messages stored and shown", result, survived == len(cases) and max(times) < 2


def stalled_senders(server: Server) -> tuple[str, str, bool]:
    """Fifty senders stop in the middle of a body. The others must not notice."""
    inspector = Inspector(server)
    path = inspector.hook.removeprefix(server.url)
    head = f"POST {path} HTTP/1.1\r\nHost: x\r\nContent-Length: 1000\r\n\r\nhalf"
    stalled = [socket.create_connection(("127.0.0.1", server.port)) for _ in range(50)]
    for connection in stalled:
        connection.sendall(head.encode())
    times = []
    for _ in range(100):
        started = time.perf_counter()
        inspector.http.post(inspector.hook).raise_for_status()
        times.append(time.perf_counter() - started)
    for connection in stalled:
        connection.close()
    median = statistics.median(times) * 1000
    stored = len(inspector.paths())
    passed = median < 100 and stored == 100
    return "50 stuck senders: waiting time for everybody else", f"{median:.0f} ms (median)", passed


def oversized(server: Server) -> tuple[str, str, bool]:
    inspector = Inspector(server)
    statuses = [
        inspector.http.post(inspector.hook, content=b"x" * size).status_code
        for size in (1_000_000, 1_000_001)
    ]
    passed = statuses == [200, 413] and len(inspector.paths()) == 1
    return (
        "Message at the size limit, and one byte over",
        f"answers {statuses[0]} and {statuses[1]}",
        passed,
    )


def signatures(server: Server) -> tuple[str, str, bool]:
    """Check invented GitHub, Stripe and Shopify requests with right and wrong conditions."""
    inspector = Inspector(server)
    right = total = 0

    def expect(valid: bool, provider: str, secret: str) -> None:
        nonlocal right, total
        request_id = inspector.newest()["id"]
        verdict = inspector.http.post(
            f"{inspector.api}/requests/{request_id}/verify",
            json={"provider": provider, "secret": secret},
        ).json()
        total += 1
        right += verdict["valid"] == valid

    for request in demo_requests():
        names = {name.lower() for name in request.get("headers", {})}
        provider = next(
            (
                provider
                for provider, header in {
                    "github": "x-hub-signature-256",
                    "stripe": "stripe-signature",
                    "shopify": "x-shopify-hmac-sha256",
                }.items()
                if header in names
            ),
            None,
        )
        if provider is None:
            continue
        headers, body = request["headers"], request["content"]
        inspector.http.post(inspector.hook, headers=headers, content=body)
        expect(True, provider, "demo-secret")
        expect(False, provider, "wrong")
        inspector.http.post(inspector.hook, headers=headers, content=body + b" ")
        expect(False, provider, "demo-secret")
    old = str(int(time.time()) - 3600)
    signature = hmac.new(b"demo-secret", f"{old}.{{}}".encode(), hashlib.sha256).hexdigest()
    inspector.http.post(
        inspector.hook, headers={"Stripe-Signature": f"t={old},v1={signature}"}, content=b"{}"
    )
    expect(False, "stripe", "demo-secret")
    return "Signature checks, right and wrong ones", f"{right} of {total} correct", right == total


def write(rows: list[tuple[str, str, bool]]) -> None:
    head = '<tr><th width="280" align="left">Test</th><th width="560" align="left">Result</th></tr>'
    lines = [f"<tr><td>{name}</td><td>{result}</td></tr>" for name, result, _ in rows]
    table = "\n".join(["<table>", head, *lines, "</table>"])
    for name in ("README.md", "docs/results.md"):
        path = ROOT / name
        before, _, rest = path.read_text(encoding="utf-8").partition("<!-- drill:start -->")
        _, _, after = rest.partition("<!-- drill:end -->")
        text = f"{before}<!-- drill:start -->\n{table}\n<!-- drill:end -->{after}"
        path.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="update the result tables")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        server, target = Server(folder, "source"), Server(folder, "target")
        server.start()
        target.start()
        try:
            rows = [
                kill_under_load(server),
                forward_across_restart(server, target),
                stalled_senders(server),
                hostile_bodies(server),
                oversized(server),
                signatures(server),
            ]
        finally:
            server.kill()
            target.kill()
    for name, result, passed in rows:
        print(f"{'ok  ' if passed else 'FAIL'}  {name}: {result}")
    if args.write:
        write(rows)
    return 0 if all(passed for *_, passed in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
