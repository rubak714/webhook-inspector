"""Build a curl command that repeats a captured request.

The input comes from strangers and the output gets pasted into a shell, so every
value is quoted and nothing can make curl read a local file.
"""

import base64
from shlex import quote

from .store import Captured

# curl works these out itself.
SKIPPED_HEADERS = {"host", "content-length", "transfer-encoding", "connection", "expect"}


def _safe_text(body: bytes) -> str | None:
    """The body as text, or None if it holds bytes that are unsafe to paste in a terminal."""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text if all(c.isprintable() or c in "\n\t" for c in text) else None


def to_curl(request: Captured, hook_url: str) -> str:
    url = hook_url + request.path + (f"?{request.query}" if request.query else "")
    method = "--head" if request.method == "HEAD" else f"-X {quote(request.method)}"
    parts = [f"curl --globoff --path-as-is {method} {quote(url)}"]
    for name, value in request.headers:
        if name.lower() not in SKIPPED_HEADERS:
            # "Name;" is how curl sends a header with an empty value.
            parts.append(f"-H {quote(f'{name}: {value}' if value else f'{name};')}")
    if request.method == "HEAD" or not request.body:
        return " \\\n  ".join(parts)
    text = _safe_text(request.body)
    if text is not None:
        parts.append(f"--data-raw {quote(text)}")  # --data-raw does not treat @ as a file name
        return " \\\n  ".join(parts)
    encoded = base64.b64encode(request.body).decode()
    parts.append("--data-binary @-")
    return f"printf %s {quote(encoded)} | base64 -d | " + " \\\n  ".join(parts)
