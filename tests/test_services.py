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


@pytest.mark.parametrize(
    ("headers", "body", "other"),
    [
        ({"X-GitHub-Delivery": "a"}, b"{}", ({"X-GitHub-Delivery": "b"}, b"{}")),
        ({"Stripe-Signature": "t=1"}, b'{"id":"1"}', ({"Stripe-Signature": "t=1"}, b'{"id":"2"}')),
    ],
)
def test_a_retry_is_counted(inspector, headers, body, other):
    for sent_headers, content in ((headers, body), other, (headers, body), (headers, body)):
        inspector.client.post(inspector.hook, headers=sent_headers, content=content)
    assert [r["attempt"] for r in inspector.list()] == [3, 2, 1, 1]
    assert inspector.latest()["attempt"] == 3


@pytest.mark.parametrize("body", [b"", b"[]", b"1", b'{"id": {}}', b"[" * 5000, b"\xff"])
def test_requests_without_an_id_are_never_repeats(inspector, body):
    for headers in ({}, {"Stripe-Signature": "t=1"}):
        for _ in range(2):
            assert inspector.client.post(inspector.hook, headers=headers, content=body).is_success
    assert {r["attempt"] for r in inspector.list()} == {1}


def test_a_broken_character_in_the_id_does_not_lose_the_request(inspector):
    body = b'{"id": "\\ud800"}'
    response = inspector.client.post(
        inspector.hook, headers={"Stripe-Signature": "t=1"}, content=body
    )
    assert response.status_code == 200
    assert inspector.latest_body() == body
