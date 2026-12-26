"""How a body is prepared for reading."""

import json

import pytest

from webhook_inspector.bodies import PRETTY_LIMIT, describe_body


def pretty(text: str) -> str | None:
    return describe_body(text.encode(), "application/json")["pretty"]


@pytest.mark.parametrize(
    "value",
    [{}, [], {"a": {}, "b": [], "c": [1, {"d": 'x,"]}:'}]}, [[[]]], {"é": "\\ \n \u2028"}],
)
def test_layout_matches_the_standard_library(value):
    for text in (json.dumps(value), json.dumps(value, ensure_ascii=False, separators=(",", ":"))):
        ascii_only = "\\u" in text
        assert pretty(text) == json.dumps(value, indent=2, ensure_ascii=ascii_only)


def test_numbers_and_duplicate_keys_stay_as_sent():
    assert pretty('{"price":10.00,"id":12345678901234567890,"id":1E5}') == (
        '{\n  "price": 10.00,\n  "id": 12345678901234567890,\n  "id": 1E5\n}'
    )


def test_nesting_cannot_blow_up_the_formatted_view():
    """100 kB of brackets used to become 90 MB of indentation."""
    body = "[" * 900 + ",".join("1" * 49_000) + "]" * 900
    described = describe_body(body.encode(), "application/json")
    assert described["pretty"] is None or len(described["pretty"]) <= PRETTY_LIMIT
    assert described["text"] == body
