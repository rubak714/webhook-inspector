"""The documents: links lead somewhere, and all tables have the same width."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md", ROOT / "SECURITY.md", *sorted((ROOT / "docs").rglob("*.md"))]


def anchors(page: Path) -> set[str]:
    """The names GitHub gives to the headings of a page."""
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
    headings = re.findall(r"^#+ (.+)$", text, re.MULTILINE)
    # Some emoji end with an invisible character (FE0F), and GitHub keeps it in the name.
    return {re.sub(r"[^\w\- \ufe0f]", "", h.lower()).replace(" ", "-") for h in headings}


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_links_lead_somewhere(page):
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
    links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
    for link in links:
        if link.startswith("http"):
            continue
        path, _, anchor = link.partition("#")
        target = (page.parent / path).resolve() if path else page
        assert target.exists(), link
        if anchor:
            assert anchor in anchors(target), link


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_tables_have_the_same_width(page):
    """GitHub sizes Markdown tables by their content, so these are HTML, always 840 pixels wide."""
    text = page.read_text(encoding="utf-8")
    if page.name != "LEARNING_JOURNAL.md":  # filled in by hand, and Markdown is easier there
        assert not re.search(r"^\|", text, re.MULTILINE)
    for head in re.findall(r"<table>\n<tr>(.*?)</tr>", text):
        assert sum(int(width) for width in re.findall(r'<th width="(\d+)"', head)) == 840, head
