"""Input from strangers: who can read it, and what it can do on the page or in a shell."""

import json
import subprocess
import sys

import pytest
from conftest import Inspector
from fastapi.testclient import TestClient

from webhook_inspector.app import create_app
from webhook_inspector.bodies import describe_body
from webhook_inspector.config import Settings
from webhook_inspector.curl import to_curl
from webhook_inspector.store import Captured

XSS = "<script>alert(1)</script>"


def test_hook_url_does_not_give_read_access(inspector):
    hook_id = inspector.hook.removeprefix("/h/")
    assert inspector.client.get(f"/b/{hook_id}").status_code == 404
    assert inspector.client.get(f"/api/bins/{hook_id}/requests").status_code == 404
    assert hook_id not in inspector.view


def test_one_inspector_cannot_read_another(client):
    mine, theirs = Inspector(client), Inspector(client)
    client.post(theirs.hook, content=b"private")
    request_id = theirs.list()[0]["id"]
    for suffix in ("", "/body"):
        assert client.get(f"{mine.api}/requests/{request_id}{suffix}").status_code == 404


def test_pages_forbid_inline_script(inspector):
    policy = inspector.client.get(inspector.view).headers["content-security-policy"]
    assert "script-src 'self';" in policy
    assert "unsafe" not in policy


def test_captured_html_is_never_served_as_html(inspector):
    inspector.client.post(
        f"{inspector.hook}/{XSS}", content=XSS, headers={"Content-Type": "text/html", "X-A": XSS}
    )
    assert XSS not in inspector.client.get(inspector.view).text
    url = f"{inspector.api}/requests/{inspector.list()[0]['id']}/body"
    raw = inspector.client.get(url)
    assert raw.headers["content-type"] == "application/octet-stream"
    assert raw.headers["content-disposition"].startswith("attachment")
    assert raw.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize(
    "body",
    [
        b"[" * 100_000,
        b'"' + b"9" * 5000 + b'"',
        b"[" + b"9" * 5000 + b"]",
        b'["\\ud800"]',
        b"[NaN]",
        b"\xff\xfe",
        b"{",
    ],
    ids=["deep", "long-string", "huge-int", "lone-surrogate", "nan", "bad-utf8", "cut-off"],
)
def test_hostile_bodies_can_still_be_shown(body):
    described = describe_body(body, "application/json")
    assert described["kind"] in ("json", "text", "binary")
    json.dumps(described, ensure_ascii=False).encode()  # what the API has to do with it


# On Windows, plain "bash" would start the Linux subsystem. Git brings the one people use.
BASH = r"C:\Program Files\Git\bin\bash.exe" if sys.platform == "win32" else "bash"


# Bash runs the generated command with a fake curl that records its arguments.
def run_curl(tmp_path, body, headers=(), path="", method="POST"):
    request = Captured(1, 0, method, path, "", list(headers), "", len(body), body)
    fake = tmp_path / "curl"
    fake.write_bytes(
        b"#!/bin/bash\nprintf '%s\\0' \"$@\" > args\n"
        b'for a in "$@"; do [ "$a" = "@-" ] && cat > stdin; done\nexit 0\n'
    )
    fake.chmod(0o755)
    command = 'PATH="$PWD:$PATH"\n' + to_curl(request, "http://host/h/x")
    (tmp_path / "command.sh").write_bytes(command.encode())
    subprocess.run([BASH, "command.sh"], cwd=tmp_path, check=True)
    args = (tmp_path / "args").read_bytes().split(b"\0")[:-1]
    stdin = tmp_path / "stdin"
    return args, stdin.read_bytes() if stdin.exists() else None


@pytest.mark.parametrize("text", ["'; touch pwned; '", "$(touch pwned)", "`touch pwned`"])
def test_curl_command_cannot_inject_shell(tmp_path, text):
    args, _ = run_curl(tmp_path, text.encode(), [("X-A", text)], path=f"/{text}")
    assert args[args.index(b"--data-raw") + 1] == text.encode()
    assert args[args.index(b"-H") + 1] == f"X-A: {text}".encode()
    assert not (tmp_path / "pwned").exists()


def test_curl_command_cannot_read_local_files(tmp_path):
    args, _ = run_curl(tmp_path, b"@/etc/passwd")
    assert args[-2:] == [b"--data-raw", b"@/etc/passwd"]


@pytest.mark.parametrize("body", [bytes(range(256)), b"\x1b[2Jhidden", "a\u202eb".encode()])
def test_curl_command_encodes_unprintable_bodies(tmp_path, body):
    args, stdin = run_curl(tmp_path, body)
    assert b"--data-binary" in args
    assert stdin == body


def test_with_a_password_strangers_can_send_but_not_create(tmp_path):
    settings = Settings(db_path=str(tmp_path / "locked.db"), password="open sesame")
    with TestClient(create_app(settings)) as client:
        for auth in (None, ("me", "wrong"), ("me", "")):
            assert client.post("/api/bins", auth=auth).status_code == 401
            refused = client.get("/", auth=auth)
            assert refused.status_code == 401
            assert refused.headers["www-authenticate"] == "Basic"  # the browser asks for it
        created = client.post("/api/bins", auth=("me", "open sesame"))
        assert created.status_code == 201
        # A service cannot type a password, so the hook URL works without it.
        assert client.post(created.json()["hook_url"]).status_code == 200
        assert client.get(created.json()["view_url"]).status_code == 200
