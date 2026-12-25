"""Turn raw body bytes into something readable, without ever trusting Content-Type."""

import json
from urllib.parse import parse_qsl

HEX_PREVIEW_BYTES = 1024


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def _pretty_json(text: str) -> str | None:
    try:
        value = json.loads(text, parse_constant=_reject_constant)
        if not isinstance(value, dict | list):
            return None
        pretty = json.dumps(value, indent=2, ensure_ascii=False)
        try:
            pretty.encode()
        except UnicodeEncodeError:  # a lone surrogate such as "\ud800"
            pretty = json.dumps(value, indent=2)
        return pretty
    except (ValueError, RecursionError):
        return None


def hex_dump(data: bytes) -> str:
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset : offset + 16]
        printable = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{offset:08x}  {chunk.hex(' '):<47}  {printable}")
    return "\n".join(lines)


def describe_body(body: bytes, content_type: str | None) -> dict:
    """Return {kind, text, pretty, fields}; kind is empty, json, form, text or binary."""
    result: dict = {"kind": "empty", "text": None, "pretty": None, "fields": None}
    if not body:
        return result
    try:
        text = body.decode("utf-8")
        if "\x00" in text:
            raise ValueError("binary")
    except ValueError:
        result.update(kind="binary", text=hex_dump(body[:HEX_PREVIEW_BYTES]))
        return result

    result.update(kind="text", text=text)
    media_type = (content_type or "").split(";")[0].strip().lower()
    if media_type == "application/x-www-form-urlencoded":
        fields = parse_qsl(text, keep_blank_values=True)
        if fields:
            result.update(kind="form", fields=fields)
            return result
    pretty = _pretty_json(text)
    if pretty is not None:
        result.update(kind="json", pretty=pretty)
    return result
