"""The experiments keep saying what the documents say about them."""

import runpy
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_rewritten_json_breaks_most_signatures():
    results = runpy.run_path(str(ROOT / "experiments/raw_bytes.py"))["survives"]()
    assert sum(results.values()) == 2
    assert len(results) == 8


def solve(clues: dict[str, str]) -> str:
    """Play the detective game from the clues alone."""
    sent, expected = (line.split()[1] for line in clues["Compare the signatures"].splitlines())
    ours, theirs = clues["Look at the configured secret"], clues["Ask the sender for the secret"]
    if sent == "(none)":
        return "lost header"
    if ours != theirs:
        return "copied space" if ours.replace(" ", "") == theirs else "wrong secret"
    if clues["Look at the raw body"] != clues["Ask the sender what was signed"]:
        return "rewritten body"
    assert sent == expected
    return "old delivery" if " 3600 " in clues["Look at the clock"] else "all fine"


def test_every_case_of_the_game_can_be_solved_from_its_clues():
    game = runpy.run_path(str(ROOT / "scripts/mystery.py"))
    cases = [game["make_case"](number) for number in range(60)]
    assert {case.answer for case in cases} == set(game["SUSPECTS"])
    for case in cases:
        assert solve(case.clues()) == case.answer
