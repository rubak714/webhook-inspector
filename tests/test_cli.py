"""The command line, apart from forwarding, which test_live.py covers."""

import logging

import pytest

from webhook_inspector.cli import HideViewIds


@pytest.mark.parametrize("path", ["/b/{}", "/ws/{}", "/api/bins/{}/requests/7?limit=5"])
def test_the_log_does_not_reveal_inspector_ids(path):
    secret = "Ab-_cdEFgh1234567890wxyz"
    args = ("127.0.0.1:5000", "GET", path.format(secret), "1.1", 200)
    record = logging.LogRecord("x", 20, "", 0, '%s - "%s %s HTTP/%s" %d', args, None)
    assert HideViewIds().filter(record)
    assert secret not in record.getMessage()
    assert path.format("Ab-_...") in record.getMessage()
