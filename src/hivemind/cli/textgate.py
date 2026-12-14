"""NOTHING THAT READS TEXT, NOTHING STARTS (the start gate for Tesseract).

MEASURED on the first Windows run, 14 Dec 2026 (docs/team/windows-2026-12-14/
run1-claim-miss.log): started from a copy of the code with no Tesseract on
PATH, the doctor said "XX Tesseract (reads text) not found" and Start went on
anyway. Every pad's panel then read '', the claim walked the whole hive row,
wandered into a field and ended "claim miss" two minutes later -- with Roblox
open and the account joined for nothing. The saved frames read 'claim hive'
the moment a tesseract was on PATH.

So Start asks what the doctor asks (cli/doctor.tesseract_checks on Linux,
cli/doctor_win.tesseract_checks on Windows; one question, two answers would
drift) and refuses BEFORE Roblox opens, in one sentence with the fix.
"""
from __future__ import annotations

import sys

from .doctor import FAIL

# What a new user is told is missing, by the doctor check's key.
MISSING = {
    "tesseract": "Tesseract, the program Hivemind reads the game's text with, was not found",
    "afr": "Tesseract is installed, but the language file it reads the game with (afr) is missing",
}


def checks(windows: bool | None = None) -> list:
    """The doctor's own Tesseract checks for this platform."""
    windows = sys.platform == "win32" if windows is None else windows
    if windows:
        from .doctor_win import tesseract_checks
    else:
        from .doctor import tesseract_checks
    return tesseract_checks()


def refusal(found: list | None = None) -> str:
    """'' when the game's text can be read; else ONE plain sentence that says
    what is missing, what it costs and the fix. A warning (the tsv config,
    amulets only) never refuses; a check that could not be run never refuses
    either -- the gate must not be the thing that stops a working install."""
    try:
        found = checks() if found is None else found
    except Exception:
        return ""
    for check in found:
        if check.status != FAIL:
            continue
        what = MISSING.get(check.key, f"{check.name}: {check.detail}")
        fix = f" To fix it: {check.fix}." if check.fix else ""
        return (f"{what}, so the bot could not read 'Claim Hive', a menu or a "
                f"shop price and would walk blind.{fix}")
    return ""
