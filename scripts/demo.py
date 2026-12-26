"""Send twelve invented webhooks, so there is something to look at.

    uv run python scripts/demo.py HOOK_URL

The senders are not real: the requests only look like GitHub, Stripe and the others. The signing
secret of the signed ones is "demo-secret".
"""

import argparse
import base64
import gzip
import hashlib
import hmac
import json
import time

import httpx

SECRET = b"demo-secret"


def sign(message: bytes) -> bytes:
    return hmac.new(SECRET, message, hashlib.sha256).digest()


def github(event: str, delivery: str, payload: dict) -> dict:
    body = json.dumps(payload).encode()
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "GitHub-Hookshot/demo",
        "X-GitHub-Event": event,
        "X-GitHub-Delivery": delivery,
        "X-Hub-Signature-256": "sha256=" + sign(body).hex(),
    }
    return {"method": "POST", "path": "/github", "headers": headers, "content": body}


def stripe(event_id: str, kind: str, amount: int) -> dict:
    payload = {"id": event_id, "type": kind, "data": {"object": {"amount": amount}}}
    body = json.dumps(payload).encode()
    now = str(int(time.time()))
    signature = sign(f"{now}.".encode() + body).hex()
    headers = {"Content-Type": "application/json", "Stripe-Signature": f"t={now},v1={signature}"}
    return {"method": "POST", "path": "/payments?env=test", "headers": headers, "content": body}


def shopify(webhook_id: str, total: str) -> dict:
    body = f'{{"id":820982911946154508,"total_price":{total},"currency":"EUR"}}'.encode()
    headers = {
        "Content-Type": "application/json",
        "X-Shopify-Topic": "orders/create",
        "X-Shopify-Webhook-Id": webhook_id,
        "X-Shopify-Hmac-Sha256": base64.b64encode(sign(body)).decode(),
    }
    return {"method": "POST", "path": "/shop", "headers": headers, "content": body}


def requests() -> list[dict]:
    push = {"ref": "refs/heads/main", "commits": [{"message": "Fix typo"}]}
    return [
        github("ping", "demo-1", {"zen": "Keep it logically awesome."}),
        {"method": "GET", "path": "/health?source=uptime"},
        stripe("evt_1", "payment_intent.succeeded", 4200),
        {"method": "POST", "path": "/contact", "data": {"name": "Ada", "message": "Hello!"}},
        github("push", "demo-2", push),
        shopify("demo-3", "10.00"),
        stripe("evt_2", "charge.refunded", 1300),
        stripe("evt_2", "charge.refunded", 1300),  # a retry
        {"method": "PUT", "path": "/files/report", "content": bytes(range(256)) * 3},
        {
            "method": "POST",
            "path": "/logs",
            "headers": {"Content-Type": "application/json", "Content-Encoding": "gzip"},
            "content": gzip.compress(json.dumps([{"level": "info", "line": 1}] * 20).encode()),
        },
        {"method": "DELETE", "path": "/users/42"},
        github("push", "demo-2", push),  # delivered again
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("hook_url", help="the URL that receives webhooks (/h/...)")
    parser.add_argument("--pause", type=float, default=0.2, help="seconds between two requests")
    args = parser.parse_args()
    with httpx.Client(trust_env=False) as client:
        for request in requests():
            response = client.request(
                request.pop("method"), args.hook_url + request.pop("path"), **request
            )
            print(response.status_code, response.request.method, response.request.url.path)
            time.sleep(args.pause)


if __name__ == "__main__":
    main()
