"""The experiments keep saying what the documents say about them."""

import runpy
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_rewritten_json_breaks_most_signatures():
    results = runpy.run_path(str(ROOT / "experiments/raw_bytes.py"))["survives"]()
    assert sum(results.values()) == 2
    assert len(results) == 8
