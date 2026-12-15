"""ROADMAP S9 offline: every screen reader over the saved frames whose answer a
person checked by eye, with how long each took. Read-only; no game.

The answers are tests/unit/test_golden.py's own tables (READERS, GOLDEN,
WRONG_TODAY, OCR, OCR_CASES), read from that file, so this tool and the test
can never disagree about what is right. A frame that is not in this checkout
(the private frames) or an OCR reader without tesseract is SKIPPED and said.

    python tools/reader_check.py [--tesseract-root DIR] [--json]

Per reader: frames tried, pass, fail, known-wrong (WRONG_TODAY: still wrong,
or now RIGHT -- then the line should move into GOLDEN), skipped, and the
median and slowest time. Readers with no checked frame anywhere are listed
last (NO_FRAME, from a code search of 15 Dec 2026; S9's live half needs them).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import statistics
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2

import hivemind

REPO = Path(hivemind.__file__).resolve().parents[2]
GOLDEN_TEST = REPO / "tests" / "unit" / "test_golden.py"

# Readers with no saved frame whose answer was checked, on 15 Dec 2026.
NO_FRAME = ("vision/bufficons.read", "vision/vicspike.find", "vision/antarena.read",
            "vision/amulet.read_choice", "vision/hurt", "vision/memorymatch",
            "vision/tokens and coins detection", "flow", "vision/questmenu.roblox_overlay")


def load_golden(path: Path = GOLDEN_TEST):
    """test_golden as a module (its tables and readers), without pytest
    collecting or running it."""
    spec = importlib.util.spec_from_file_location("_golden_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@dataclass
class Tally:
    tried: int = 0
    passed: int = 0
    failed: list = field(default_factory=list)       # (frame, want, got)
    still_wrong: int = 0
    now_right: list = field(default_factory=list)    # frames
    skipped: list = field(default_factory=list)      # (frame, why)
    times: list = field(default_factory=list)        # seconds

    def row(self, name: str) -> str:
        ms = [t * 1000 for t in self.times]
        timing = (f"{statistics.median(ms):7.1f} ms median, {max(ms):7.1f} ms slowest"
                  if ms else "            not run")
        extra = []
        if self.still_wrong:
            extra.append(f"{self.still_wrong} known-wrong")
        if self.now_right:
            extra.append(f"{len(self.now_right)} known-wrong NOW RIGHT")
        if self.skipped:
            extra.append(f"{len(self.skipped)} skipped")
        verdict = "FAIL" if self.failed else ("PASS" if self.passed else "----")
        return (f"{verdict}  {name:<12} {self.passed:>3}/{self.tried:<3} right  {timing}"
                + (f"   ({', '.join(extra)})" if extra else ""))


def same(got, want) -> bool:
    if isinstance(want, float) and isinstance(got, (int, float)):
        return abs(got - want) <= 0.01        # bar fills, as test_golden compares them
    return got == want


def check(golden, ocr_ok: bool, clock=time.perf_counter) -> dict[str, Tally]:
    tallies: dict[str, Tally] = {name: Tally() for name in golden.READERS}
    cases = [(frame, reader, want, False)
             for frame, answers in golden.GOLDEN.items() for reader, want in answers.items()]
    cases += [(frame, reader, want, True) for frame, reader, want, _why in golden.WRONG_TODAY]
    frames: dict[str, object] = {}
    for frame, reader, want, known_wrong in cases:
        tally = tallies[reader]
        needs_ocr = reader in golden.OCR or (frame, reader) in getattr(golden, "OCR_CASES", set())
        if needs_ocr and not ocr_ok:
            tally.skipped.append((frame, "no tesseract"))
            continue
        if frame not in frames:
            path = golden.FIX / frame
            frames[frame] = cv2.imread(str(path)) if path.exists() else None
        image = frames[frame]
        if image is None:
            tally.skipped.append((frame, "frame not in this checkout"))
            continue
        tally.tried += 1
        start = clock()
        try:
            got = golden.READERS[reader](image)
        except Exception as exc:                 # a reader that raises is a fail, said
            got = f"raised {type(exc).__name__}: {exc}"
        tally.times.append(clock() - start)
        right = same(got, want)
        if known_wrong:
            if right:
                tally.now_right.append(frame)
            else:
                tally.still_wrong += 1
        elif right:
            tally.passed += 1
        else:
            tally.failed.append((frame, want, got))
    return tallies


def report(tallies: dict[str, Tally], ocr_ok: bool) -> str:
    lines = ["Screen readers on the saved frames with checked answers (tests/unit/test_golden.py)",
             f"tesseract: {'found' if ocr_ok else 'NOT found, OCR readers skipped'}", ""]
    for name in sorted(tallies):
        lines.append(tallies[name].row(name))
    for name in sorted(tallies):
        for frame, want, got in tallies[name].failed:
            lines.append(f"  FAIL {name} on {frame}: wanted {want!r}, got {got!r}")
        for frame in tallies[name].now_right:
            lines.append(f"  NOW RIGHT {name} on {frame}: move it from WRONG_TODAY into GOLDEN")
    total = sum(t.tried for t in tallies.values())
    bad = sum(len(t.failed) for t in tallies.values())
    secs = sum(sum(t.times) for t in tallies.values())
    lines += ["", f"{total} reads, {bad} wrong, {secs:.2f} s in all",
              "No checked frame at all (not testable offline): " + ", ".join(NO_FRAME)]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tesseract-root", type=Path,
                        help="a folder holding tesseract/ (e.g. installer/build/app)")
    parser.add_argument("--json", action="store_true", help="the tallies as JSON")
    args = parser.parse_args(argv)
    if args.tesseract_root:
        from hivemind.datapaths import use_bundled_tesseract
        use_bundled_tesseract(root=args.tesseract_root)
    ocr_ok = shutil.which("tesseract") is not None
    tallies = check(load_golden(), ocr_ok)
    if args.json:
        print(json.dumps({name: {"tried": t.tried, "passed": t.passed,
                                 "failed": [[f, repr(w), repr(g)] for f, w, g in t.failed],
                                 "still_wrong": t.still_wrong, "now_right": t.now_right,
                                 "skipped": t.skipped, "seconds": t.times}
                          for name, t in tallies.items()}, indent=1))
    else:
        print(report(tallies, ocr_ok))
    return 1 if any(t.failed for t in tallies.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
