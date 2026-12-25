"""Check webhook signatures the way each provider documents it.

The signature covers the exact bytes sent, which is why bodies are stored raw.
"""

import base64
import binascii
import hashlib
import hmac
from collections.abc import Callable
from dataclasses import dataclass

from .store import Captured

TOLERANCE_SECONDS = 300


@dataclass(frozen=True)
class Verdict:
    valid: bool
    provider: str
    reason: str


class SignatureProblem(Exception):
    """The request cannot be checked: a header or the secret is missing or malformed."""


def _need(request: Captured, name: str) -> str:
    value = request.header(name)
    if not value:
        raise SignatureProblem(f"The request has no {name} header.")
    return value


def _digest(key: bytes, message: bytes) -> bytes:
    return hmac.new(key, message, hashlib.sha256).digest()


def _matches(expected: str, candidates: list[str]) -> bool:
    # Compare bytes: compare_digest refuses non-ASCII strings, and headers can hold them.
    return any(hmac.compare_digest(expected.encode(), c.encode()) for c in candidates)


# Each check returns (signature matches, signed timestamp or None).
Check = tuple[bool, str | None]


def _github(request: Captured, secret: str) -> Check:
    sent = _need(request, "X-Hub-Signature-256")
    return _matches("sha256=" + _digest(secret.encode(), request.body).hex(), [sent]), None


def _shopify(request: Captured, secret: str) -> Check:
    sent = _need(request, "X-Shopify-Hmac-Sha256")
    expected = base64.b64encode(_digest(secret.encode(), request.body)).decode()
    return _matches(expected, [sent]), None


def _slack(request: Captured, secret: str) -> Check:
    sent = _need(request, "X-Slack-Signature")
    timestamp = _need(request, "X-Slack-Request-Timestamp")
    message = b"v0:" + timestamp.encode() + b":" + request.body
    return _matches("v0=" + _digest(secret.encode(), message).hex(), [sent]), timestamp


def _stripe(request: Captured, secret: str) -> Check:
    pairs = [p.strip().partition("=") for p in _need(request, "Stripe-Signature").split(",")]
    timestamp = next((v for k, _, v in pairs if k == "t"), None)
    if timestamp is None:
        raise SignatureProblem("The Stripe-Signature header has no t= timestamp.")
    message = timestamp.encode() + b"." + request.body
    sent = [v for k, _, v in pairs if k == "v1"]
    return _matches(_digest(secret.encode(), message).hex(), sent), timestamp


def _standard(request: Captured, secret: str) -> Check:
    message_id = _need(request, "webhook-id")
    timestamp = _need(request, "webhook-timestamp")
    sent = _need(request, "webhook-signature").split()
    try:
        key = base64.b64decode(secret.removeprefix("whsec_"), validate=True)
    except (binascii.Error, ValueError):
        raise SignatureProblem("A Standard Webhooks secret must be base64.") from None
    message = f"{message_id}.{timestamp}.".encode() + request.body
    expected = "v1," + base64.b64encode(_digest(key, message)).decode()
    return _matches(expected, sent), timestamp


# provider -> (header that identifies it, check)
PROVIDERS: dict[str, tuple[str, Callable[[Captured, str], Check]]] = {
    "github": ("X-Hub-Signature-256", _github),
    "stripe": ("Stripe-Signature", _stripe),
    "slack": ("X-Slack-Signature", _slack),
    "shopify": ("X-Shopify-Hmac-Sha256", _shopify),
    "standard": ("webhook-signature", _standard),
}


def detect_provider(request: Captured) -> str | None:
    return next((p for p, (header, _) in PROVIDERS.items() if request.header(header)), None)


def verify(request: Captured, provider: str, secret: str) -> Verdict:
    try:
        matches, timestamp = PROVIDERS[provider][1](request, secret)
        if not matches:
            return Verdict(False, provider, "The signature does not match this secret and body.")
        if timestamp is not None:
            try:
                age = abs(request.received_at - int(timestamp))
            except ValueError:
                raise SignatureProblem("The signed timestamp is not a number.") from None
            if age > TOLERANCE_SECONDS:
                return Verdict(
                    False,
                    provider,
                    f"The signature matches, but it was signed {age:.0f} seconds away from"
                    f" arrival (limit {TOLERANCE_SECONDS}). It may be a replay.",
                )
        return Verdict(True, provider, "The signature matches.")
    except SignatureProblem as problem:
        return Verdict(False, provider, str(problem))
