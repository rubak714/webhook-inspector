"""Signature checks, against the providers' own published examples where they exist."""

import base64
import hashlib
import hmac
import time

import pytest

from webhook_inspector.signatures import detect_provider, verify
from webhook_inspector.store import Captured


def request(body: bytes, headers: dict[str, str], received_at: float = 0) -> Captured:
    return Captured(1, received_at, "POST", "", "", list(headers.items()), "", len(body), body)


SLACK_BODY = (
    b"token=xyzz0WbapA4vBCDEFasx0q6G&team_id=T1DC2JH3J&team_domain=testteamnow"
    b"&channel_id=G8PSS9T3V&channel_name=foobar&user_id=U2CERLKJA&user_name=roadrunner"
    b"&command=%2Fwebhook-collect&text=&response_url=https%3A%2F%2Fhooks.slack.com%2Fcommands"
    b"%2FT1DC2JH3J%2F397700885554%2F96rGlfmibIGlgcZRskXaIFfN"
    b"&trigger_id=398738663015.47445629121.803a0bc887a14d10d2c447fce8b6703c"
)
STRIPE_SIGNED = hmac.new(b"whsec_test", b"1700000000.{}", hashlib.sha256).hexdigest()
SHOPIFY_SIGNED = base64.b64encode(hmac.new(b"shop", b"{}", hashlib.sha256).digest()).decode()

CASES = {
    # docs.github.com: Validating webhook deliveries
    "github": (
        "It's a Secret to Everybody",
        request(
            b"Hello, World!",
            {
                "X-Hub-Signature-256": "sha256="
                "757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17"
            },
        ),
    ),
    # api.slack.com: Verifying requests from Slack
    "slack": (
        "8f742231b10e8888abcd99yyyzzz85a5",
        request(
            SLACK_BODY,
            {
                "X-Slack-Request-Timestamp": "1531420618",
                "X-Slack-Signature": "v0="
                "a2114d57b48eac39b9ad189dd8316235a7b4a8d21a10bd27519666489c69b503",
            },
            1531420618,
        ),
    ),
    # standardwebhooks.com reference libraries
    "standard": (
        "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw",
        request(
            b'{"test": 2432232314}',
            {
                "webhook-id": "msg_p5jXN8AQM9LWM0D4loKWxJek",
                "webhook-timestamp": "1614265330",
                "webhook-signature": "v1,bm9ldHU= v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE=",
            },
            1614265330,
        ),
    ),
    # No published example with a secret, so these two are signed here.
    "stripe": (
        "whsec_test",
        request(
            b"{}",
            {"Stripe-Signature": f"t=1700000000,v1=00,v1={STRIPE_SIGNED},v0=11"},
            1700000000,
        ),
    ),
    "shopify": ("shop", request(b"{}", {"X-Shopify-Hmac-Sha256": SHOPIFY_SIGNED})),
}


@pytest.mark.parametrize("provider", CASES)
def test_valid_wrong_secret_and_changed_body(provider):
    secret, good = CASES[provider]
    assert detect_provider(good) == provider
    assert verify(good, provider, secret).valid
    assert not verify(good, provider, "d3Jvbmc=").valid
    tampered = request(good.body + b" ", dict(good.headers), good.received_at)
    assert not verify(tampered, provider, secret).valid


@pytest.mark.parametrize("provider", CASES)
def test_missing_headers_are_explained(provider):
    verdict = verify(request(b"{}", {}), provider, "d3Jvbmc=")
    assert not verdict.valid
    assert "header" in verdict.reason


def test_old_timestamp_is_reported_as_a_replay():
    secret, good = CASES["slack"]
    late = request(good.body, dict(good.headers), good.received_at + 301)
    verdict = verify(late, "slack", secret)
    assert not verdict.valid
    assert "replay" in verdict.reason


@pytest.mark.parametrize(
    ("provider", "headers"),
    [
        ("github", {"X-Hub-Signature-256": "sha256=é"}),
        ("stripe", {"Stripe-Signature": "garbage"}),
        ("standard", {"webhook-id": "a", "webhook-timestamp": "b", "webhook-signature": "é"}),
    ],
)
def test_malformed_headers_do_not_crash(provider, headers):
    assert not verify(request(b"{}", headers), provider, "not base64!").valid


def test_verify_endpoint_uses_the_captured_bytes(inspector):
    body, now = b'{ "spacing":   "matters" }', str(int(time.time()))
    signature = hmac.new(b"s3cret", f"{now}.".encode() + body, hashlib.sha256).hexdigest()
    headers = {"Stripe-Signature": f"t={now},v1={signature}"}
    inspector.client.post(inspector.hook, content=body, headers=headers)
    latest = inspector.latest()
    assert latest["signature_provider"] == "stripe"
    url = f"{inspector.api}/requests/{latest['id']}/verify"
    result = inspector.client.post(url, json={"provider": "stripe", "secret": "s3cret"}).json()
    assert result["valid"], result


def github(signed: bytes, arrived: bytes, secret: str = "s3cret") -> Captured:
    digest = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return request(arrived, {"X-Hub-Signature-256": f"sha256={digest}"})


@pytest.mark.parametrize(
    ("signed", "arrived", "typed_secret", "explanation"),
    [
        (b'{"a":1}', b'{"a":1}', "s3cret\n", "space or a line break around"),
        (b'{"a":1}', b'{"a":1}\n', "s3cret", "line break at the end"),
        (b'{"a":1}\n', b'{"a":1}', "s3cret", "line break at the end"),
        (b'{"a":1,"b":"\xc3\xa9"}', b'{"a": 1, "b": "\\u00e9"}', "s3cret", "different spacing"),
        (b'{"a":1}', b'{"a":2}', "s3cret", "does not match this secret and body"),
        (b"[" * 5000, b"[" * 5001, "s3cret", "does not match this secret and body"),
    ],
)
def test_the_usual_mistakes_are_named(signed, arrived, typed_secret, explanation):
    verdict = verify(github(signed, arrived), "github", typed_secret)
    assert not verdict.valid
    assert explanation in verdict.reason
