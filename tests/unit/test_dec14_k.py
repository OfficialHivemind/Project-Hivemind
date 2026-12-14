"""AZ: the tester's report form in docs/TESTING.md stays whole."""
import pathlib
import re

import pytest

import hivemind

GUIDE = pathlib.Path(hivemind.__file__).resolve().parents[2] / "docs" / "TESTING.md"


def form():
    if not GUIDE.exists():
        pytest.skip("docs/TESTING.md is not in this tree")
    text = GUIDE.read_text(encoding="utf-8")
    start = text.index("### The report form")
    return text, text[start:text.index("### The debug bundle")]


def test_the_form_has_its_eight_lines_and_sits_under_what_to_report():
    text, section = form()
    assert text.index("## What to report, and how") < text.index("### The report form")
    block = section.split("```")[1]
    assert re.findall(r"(?m)^(\d)\. ", block) == list("12345678")
    assert len(block.splitlines()) <= 40                      # one page


def test_the_form_asks_for_the_lines_the_bot_really_prints():
    _text, section = form()
    for words in ('"RUN END"', "Do not press Start yet:", '"screen check"', '"server.join"',
                  '"capture:"', '"game settings:"', "var/incidents", "var/badreads"):
        assert words in section, words
    src = pathlib.Path(hivemind.__file__).resolve().parents[2]
    farm = (src / "scripts" / "run_farm.py").read_text(encoding="utf-8")
    assert "RUN END" in farm and "server.join:" in farm and "screen check" in farm
    assert "capture: " in (src / "src/hivemind/telemetry/framerate.py").read_text(encoding="utf-8") \
        or "capture:" in farm
    assert "Do not press Start yet:" in (src / "src/hivemind/cli/doctor.py").read_text(encoding="utf-8")


def test_the_form_warns_about_the_link_and_the_username():
    _text, section = form()
    assert "share link" in section and "Roblox username" in section
