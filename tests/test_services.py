"""Recognising senders and repeated deliveries."""

import pytest


@pytest.mark.parametrize(
    ("headers", "service", "event"),
    [
        ({"X-GitHub-Event": "push"}, "GitHub", "push"),
        ({"X-Gitlab-Event": "Push Hook"}, "GitLab", "Push Hook"),
        ({"x-shopify-topic": "orders/create"}, "Shopify", "orders/create"),
        ({"Stripe-Signature": "t=1,v1=0"}, "Stripe", None),
        ({"X-Slack-Signature": "v0=0"}, "Slack", None),
        ({"User-Agent": "GitHub-Hookshot"}, None, None),
    ],
)
def test_the_sender_is_recognised_by_its_headers(inspector, headers, service, event):
    inspector.client.post(inspector.hook, headers=headers)
    [request] = inspector.list()
    assert (request["service"], request["event"]) == (service, event)
