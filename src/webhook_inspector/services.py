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
