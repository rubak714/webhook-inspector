"""The numbers on the overview page."""

import time

from webhook_inspector.overview import overview
from webhook_inspector.store import Captured


def sent(minutes_ago: int, method="POST", size=10, attempt=1, headers=()) -> Captured:
    received = time.time() - 60 * minutes_ago
    return Captured(1, received, method, "", "", list(headers), "", size, b"", attempt)


def test_numbers_add_up():
    github = [("X-GitHub-Event", "push")]
    result = overview(
        [sent(0), sent(0, "GET", 5), sent(3, attempt=2, headers=github), sent(59), sent(500)]
    )
    assert (result["total"], result["bytes"], result["largest"]) == (5, 45, 10)
    assert result["repeats"] == 1
    assert result["methods"] == [("POST", 4), ("GET", 1)]
    assert result["services"] == [("Unknown sender", 4), ("GitHub", 1)]
    assert (result["per_minute"][-1], result["per_minute"][-4], result["per_minute"][0]) == (
        2,
        1,
        1,
    )
    assert sum(result["per_minute"]) == 4  # the one from 500 minutes ago is outside


def test_an_empty_inspector_has_an_overview(inspector):
    result = inspector.client.get(f"{inspector.api}/overview").json()
    assert (result["total"], result["largest"], result["methods"]) == (0, 0, [])
