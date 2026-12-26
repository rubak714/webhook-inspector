"""The page has no build step that could catch a typing mistake, so these tests do."""

import re

import pytest

from webhook_inspector.app import STATIC


@pytest.mark.parametrize(
    ("scripts", "page"),
    [(["inspector.js", "overview.js"], "inspector.html"), (["home.js"], "home.html")],
)
def test_every_element_the_scripts_ask_for_exists(scripts, page):
    script = "".join((STATIC / name).read_text(encoding="utf-8") for name in scripts)
    asked = set(re.findall(r'(?:\$|getElementById)\("([\w-]+)"\)', script))
    ids = re.findall(r'id="([\w-]+)"', (STATIC / page).read_text(encoding="utf-8"))
    assert len(ids) == len(set(ids)), "an id is used twice"
    assert asked
    assert asked <= set(ids)


def test_captured_text_can_never_become_html():
    for script in STATIC.glob("*.js"):
        text = script.read_text(encoding="utf-8")
        code = "\n".join(line for line in text.splitlines() if not line.strip().startswith("//"))
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", code)


def test_pages_use_no_inline_script_or_style():
    for page in STATIC.glob("*.html"):
        assert not re.search(r"<style|\sstyle=|\son\w+=|<script>", page.read_text(encoding="utf-8"))
