"""The page in a real browser. Needs `uv sync --group browser`, and is skipped without it."""

import hashlib
import hmac
import json
import os

import httpx
import pytest
from conftest import running

playwright = pytest.importorskip("playwright.sync_api")
expect = playwright.expect

HOSTILE = "<img src=x onerror='window.hacked=1'><script>window.hacked=1</script>"


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as p:
        # CHROMIUM is the path of an installed browser, if there is one already.
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        yield browser
        browser.close()


@pytest.fixture
def page(browser, tmp_path):
    """A fresh inspector, open and connected. Any error on the page fails the test."""
    with running(tmp_path / "test.db") as server:
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(server)
        page.click("#create")
        expect(page.locator("#live")).to_have_text("Live")
        yield page
        page.close()
        assert not errors


def send(page, path="", **kwargs):
    httpx.post(page.input_value("#hook-url") + path, **kwargs).raise_for_status()


def test_requests_appear_without_reloading(page):
    send(page, "/orders", json={"id": 1})
    expect(page.locator("#list li")).to_have_count(1)
    expect(page.locator("#path")).to_contain_text("/orders")
    send(page, "/refunds", json={"id": 2})
    expect(page.locator("#list li")).to_have_count(2)


def test_html_from_strangers_stays_text(page):
    send(page, "/x", content=HOSTILE, headers={"Content-Type": "text/html", "X-Name": HOSTILE})
    send(page, "/form", data={HOSTILE: HOSTILE})
    for item in (0, 1):
        page.locator("#list button").nth(item).click()
        expect(page.locator("#request")).to_contain_text("onerror")
        assert page.locator("#detail img, #detail script").count() == 0
    assert page.evaluate("window.hacked") is None


def test_signature_check(page):
    body = json.dumps({"action": "opened"}).encode()
    signature = "sha256=" + hmac.new(b"right", body, hashlib.sha256).hexdigest()
    send(page, content=body, headers={"X-Hub-Signature-256": signature})
    for secret, verdict in (("wrong", "Not valid"), ("right", "Valid")):
        page.fill("#secret", secret)
        page.click("#verify button")
        expect(page.locator("#verdict")).to_contain_text(verdict)


def test_every_button_can_be_reached_from_the_overview(page):
    """A chart once lay over the buttons. A click fails if something else is in the way."""
    send(page, json={})
    page.click("#open-overview")
    expect(page.locator("#tiles")).to_be_visible()
    page.click("#copy-hook", trial=True)
    page.click("#clear", trial=True)
    page.click("#open-response")
    page.fill("#response-form [name=status]", "503")
    page.click("#response-form .primary")
    expect(page.locator("#response-dialog")).to_be_hidden()
    assert httpx.post(page.input_value("#hook-url")).status_code == 503
