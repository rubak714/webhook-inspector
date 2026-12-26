"""Recognise who sent a webhook, what it is about, and whether it was sent before."""

import json

from .store import Captured

# service -> (header that gives it away, header that names the event)
SERVICES = {
    "GitHub": ("X-GitHub-Event", "X-GitHub-Event"),
    "GitLab": ("X-Gitlab-Event", "X-Gitlab-Event"),
    "Shopify": ("X-Shopify-Topic", "X-Shopify-Topic"),
    "Stripe": ("Stripe-Signature", None),
    "Slack": ("X-Slack-Signature", None),
    "Twilio": ("X-Twilio-Signature", None),
    "Discord": ("X-Signature-Ed25519", None),
    "Standard Webhooks": ("webhook-signature", None),
}


def recognise(request: Captured) -> tuple[str | None, str | None]:
    """Return (service, event). Headers can be faked, so this is a hint and not a proof."""
    for service, (marker, event) in SERVICES.items():
        if request.header(marker):
            return service, request.header(event) if event else None
    return None, None


DELIVERY_HEADERS = ("X-GitHub-Delivery", "X-Shopify-Webhook-Id", "webhook-id", "Idempotency-Key")
# These two name the event inside the body instead.
DELIVERY_FIELDS = {"Stripe-Signature": "id", "X-Slack-Signature": "event_id"}


def delivery_id(headers: list[tuple[str, str]], body: bytes) -> str | None:
    """The sender's own name for this delivery. A retry carries the same one."""
    sent = {name.lower(): value for name, value in headers}
    for header in DELIVERY_HEADERS:
        if value := sent.get(header.lower()):
            return f"{header}:{value}"
    for header, field in DELIVERY_FIELDS.items():
        if header.lower() in sent:
            try:
                value = json.loads(body)[field]
            except (ValueError, RecursionError, KeyError, TypeError, IndexError):
                return None
            # ascii() because JSON allows lone surrogates, which SQLite cannot store.
            return f"{header}:{ascii(value)}" if isinstance(value, str) else None
    return None
