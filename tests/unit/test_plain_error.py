"""Test my setup says errors in plain words (plainerror), with no Python type
name in front except for a surprise, where the name is what a bug report needs."""
from __future__ import annotations

import errno
from pathlib import Path

import pytest

import hivemind
from hivemind.plainerror import plain_error

REPO = Path(hivemind.__file__).resolve().parents[2]


def test_our_own_sentence_is_said_as_it_is():
    said = plain_error(RuntimeError("Roblox is not installed: get it from roblox.com"))
    assert said == "Roblox is not installed: get it from roblox.com"


@pytest.mark.parametrize("exc, words", [
    (FileNotFoundError(errno.ENOENT, "No such file", "C:/x/y.png"), "a file Hivemind needs is missing: C:/x/y.png"),
    (PermissionError(errno.EACCES, "denied", "C:/x"), "refused access: C:/x"),
    (TimeoutError("slow"), "took too long"),
    (ConnectionResetError("reset"), "connection dropped"),
    (OSError(errno.ENOSPC, "No space left"), "the disk is full"),
    (MemoryError(), "ran out of memory"),
])
def test_everyday_failures_are_plain(exc, words):
    said = plain_error(exc)
    assert words in said
    assert type(exc).__name__ not in said


def test_a_surprise_keeps_its_name_after_a_plain_lead():
    said = plain_error(KeyError("slot"))
    assert said.startswith("something unexpected went wrong (")
    assert "KeyError" in said
    assert plain_error(ValueError()) == "something unexpected went wrong (ValueError)"


def test_an_empty_runtime_error_still_says_something():
    assert plain_error(RuntimeError()) == "something went wrong"


def test_test_my_setup_uses_it_everywhere_it_shows_an_error():
    check = (REPO / "src/hivemind/act/checkgame.py").read_text(encoding="utf-8")
    window = (REPO / "src/hivemind/gui/window.py").read_text(encoding="utf-8")
    assert "type(exc).__name__" not in check
    assert check.count("plain_error(exc)") == 2
    assert 'could not run: {plain_error(exc)}' in window
