"""BEFORE YOU START: the tester guide's ten lines, in the app (the Help page).

ONE SOURCE: the table under "## Before you start" in docs/TESTING.md, its
Windows or Linux column by the platform this runs on. No sentence of it lives
in code; both installers copy docs/TESTING.md beside src/ for this. No guide
on disk (an old package) means no card, never a wrong one.

No Qt here: `rows` and `as_html` are plain text in, plain text out.
"""
from __future__ import annotations

import html
import os
import re
from pathlib import Path

from ..datapaths import _PACKAGE_ROOT

TITLE = "Before you start"
SECTION = "## Before you start"
GUIDE = ("docs", "TESTING.md")
ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)\|(.*)\|\s*$")
# What the guide's table carries for a reader of the FILE and a card must not
# show: who checked a cell, and Markdown's marks.
CHECKED_BY = re.compile(r"\s*\*\(from the lead\)\*")
MARKS = re.compile(r"\*\*|`")


def plain(cell: str) -> str:
    """A table cell as plain words: no "(from the lead)", no ** or `."""
    return " ".join(MARKS.sub("", CHECKED_BY.sub("", cell)).split())


def guide_path(root: Path | None = None) -> Path:
    return Path(root or _PACKAGE_ROOT).joinpath(*GUIDE)


def rows(windows: bool | None = None, text: str | None = None) -> list[str]:
    """The ten lines for this platform, in order, in PLAIN TEXT (`plain`).
    Each cell stands by itself: the card shows one column, so the guide
    writes every Linux cell out. [] when the guide or its table is not there."""
    windows = os.name == "nt" if windows is None else windows
    if text is None:
        try:
            text = guide_path().read_text(encoding="utf-8")
        except OSError:
            return []
    at = text.find(SECTION)
    if at < 0:
        return []
    end = text.find("\n## ", at + len(SECTION))
    out = []
    for line in text[at:end if end > 0 else len(text)].splitlines():
        found = ROW.match(line)
        if not found:
            continue
        win, linux = found.group(2).strip(), found.group(3).strip()
        out.append(plain(win if windows else linux))
    return out


def as_html(lines: list[str]) -> str:
    """The lines as the Help card's rich text: numbered, every word escaped."""
    return "<br>".join(f"<b>{n}.</b>&nbsp; {html.escape(line, quote=False)}"
                       for n, line in enumerate(lines, 1))
