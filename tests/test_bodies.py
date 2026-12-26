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


def test_multipart_form_shows_fields_and_files():
    body = (
        b'--b\r\nContent-Disposition: form-data; name="title"\r\n\r\nHello \xc3\xa9\r\n'
        b'--b\r\nContent-Disposition: form-data; name="doc"; filename="a.bin"\r\n'
        b"Content-Type: application/octet-stream\r\n\r\n\x00\x01\x02\r\n--b--\r\n"
    )
    described = describe_body(body, "multipart/form-data; boundary=b")
    assert described["kind"] == "form"
    assert described["fields"] == [("title", "Hello é"), ("doc", "file a.bin, 3 bytes")]


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (b"hello", "multipart/form-data"),
        (b"hello", "multipart/form-data; boundary=x"),
        (b"--x\r\n\r\n", "multipart/form-data; boundary=x"),
        (b"--x\r\nContent-Disposition: \xff\r\n\r\na\r\n--x--", "multipart/form-data; boundary=x"),
        (b"--x", "multipart/form-data; boundary=\xe9\r\nX: y"),
    ],
)
def test_broken_multipart_does_not_crash(body, content_type):
    json.dumps(describe_body(body, content_type), ensure_ascii=False).encode()
