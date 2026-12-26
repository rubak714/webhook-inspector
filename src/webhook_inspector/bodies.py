"""Turn raw body bytes into something readable, without ever trusting Content-Type."""

import json
import re
import zlib
from urllib.parse import parse_qsl

HEX_PREVIEW_BYTES = 1024
RAW_FORM_PREVIEW_BYTES = 10_000
MAX_FORM_PARTS = 1000
UNPACK_LIMIT = 1_000_000  # a small zip bomb can unpack to gigabytes
FORM_PARAMETER = re.compile(r'\b(name|filename)="([^"]*)"')


# Indenting deeply nested JSON can make it hundreds of times larger, so there is a stop.
PRETTY_LIMIT = 5_000_000
JSON_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[\[\]{},:]|[^\s\[\]{},:"]+')


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def _pretty_json(text: str) -> str | None:
    """Indent JSON by moving whitespace only, so every number and escape stays as it was sent."""
    try:
        value = json.loads(text, parse_constant=_reject_constant, parse_int=str, parse_float=str)
    except (ValueError, RecursionError):
        return None
    if not isinstance(value, dict | list):
        return None
    parts, size, depth, previous = [], 0, 0, ""
    for lexeme in JSON_TOKEN.findall(text):
        if lexeme in "]}":
            depth -= 1
            piece = lexeme if previous in ("[", "{") else "\n" + "  " * depth + lexeme
        elif previous in ("[", "{", ","):
            piece = "\n" + "  " * depth + lexeme
        else:
            piece = lexeme
        if lexeme in "[{":
            depth += 1
        elif lexeme == ":":
            piece = ": "
        size += len(piece)
        if size > PRETTY_LIMIT:
            return None
        parts.append(piece)
        previous = lexeme
    return "".join(parts)


def hex_dump(data: bytes) -> str:
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset : offset + 16]
        printable = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{offset:08x}  {chunk.hex(' '):<47}  {printable}")
    return "\n".join(lines)


def _multipart_fields(body: bytes, content_type: str) -> list[tuple[str, str]] | None:
    """Read a multipart form. Files are shown by name and size only."""
    boundary = re.search(r'boundary="?([^";\s]+)', content_type, re.IGNORECASE)
    if not boundary:
        return None
    delimiter = b"\r\n--" + boundary[1].encode("latin-1", "replace")
    fields = []
    for part in (b"\r\n" + body).split(delimiter, MAX_FORM_PARTS + 1)[1 : MAX_FORM_PARTS + 1]:
        head, _, content = part.partition(b"\r\n\r\n")
        parameters = dict(FORM_PARAMETER.findall(head.decode("utf-8", "replace")))
        if "name" not in parameters:
            continue  # the closing "--", or something that is not a form field
        if "filename" in parameters:
            shown = f"file {parameters['filename']}, {len(content)} bytes"
        else:
            shown = content.decode("utf-8", "replace")
        fields.append((parameters["name"], shown))
    return fields or None


def unpack(body: bytes, encoding: str | None) -> bytes:
    """Undo gzip or deflate for reading, up to a limit. Anything else comes back unchanged."""
    if (encoding or "").strip().lower() not in ("gzip", "deflate"):
        return body
    try:
        # 32 + 15 accepts both the gzip and the zlib header.
        return zlib.decompressobj(47).decompress(body, UNPACK_LIMIT)
    except zlib.error:
        return body


def describe_body(body: bytes, content_type: str | None) -> dict:
    """Return {kind, text, pretty, fields}; kind is empty, json, form, text or binary."""
    result: dict = {"kind": "empty", "text": None, "pretty": None, "fields": None}
    if not body:
        return result
    media_type = (content_type or "").split(";")[0].strip().lower()
    if media_type == "multipart/form-data":
        fields = _multipart_fields(body, content_type or "")
        if fields:
            shown = body[:RAW_FORM_PREVIEW_BYTES].decode("utf-8", "replace")
            result.update(kind="form", text=shown, fields=fields)
            return result
    try:
        text = body.decode("utf-8")
        if "\x00" in text:
            raise ValueError("binary")
    except ValueError:
        result.update(kind="binary", text=hex_dump(body[:HEX_PREVIEW_BYTES]))
        return result

    result.update(kind="text", text=text)
    if media_type == "application/x-www-form-urlencoded":
        fields = parse_qsl(text, keep_blank_values=True)
        if fields:
            result.update(kind="form", fields=fields)
            return result
    pretty = _pretty_json(text)
    if pretty is not None:
        result.update(kind="json", pretty=pretty)
    return result
