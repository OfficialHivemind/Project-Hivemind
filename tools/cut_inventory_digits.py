"""Cut the inventory's count glyphs into a digit template set (ROADMAP WN10).

Each labelled page's rows are found (act/inventory_look.rows_on), each row's
title read by tesseract and matched to a name in that page's labels, and the
count's glyphs (act/inventory_look.count_glyphs) paired with the label's own
characters -- "x83" for a count of "83", "15/15" for a capped one. A row
whose glyph count does not equal its label's length is skipped and said, so
a missed or extra glyph never teaches a wrong digit. A glyph that already
matches a template of its character at DUPLICATE or better is not kept again.

    python tools/cut_inventory_digits.py [--labels FILE] [--pages page-00.png ...]
                                         [--out data/templates/inventory_digits/linux]

By default only the pages a person checked by eye (page-00 and page-03 of
tests/fixtures/inventory/linux-20261214, labels.json `_note`) are cut: the
other pages' labels are the model's transcription. A Windows set is cut the
same way into .../inventory_digits/windows from Windows pages and labels.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

import hivemind
from hivemind.act import inventory_look as look
from hivemind.vision import digits

REPO = Path(hivemind.__file__).resolve().parents[2]
FIXTURE = REPO / "tests" / "fixtures" / "inventory" / "linux-20261214"
EYE_CHECKED = ("page-00.png", "page-03.png")
DUPLICATE = 0.97


def expected(count: str) -> str:
    count = str(count or "").strip()
    return count if "/" in count else ("x" + count if count else "")


def cut(labels_file: Path, pages, out: Path, say=print) -> digits.TemplateSet:
    body = json.loads(labels_file.read_text(encoding="utf-8"))["pages"]
    ts = digits.TemplateSet()
    for name in pages:
        page = cv2.imread(str(labels_file.parent / name))
        if page is None:
            say(f"{name}: not found, skipped")
            continue
        wanted = {look._slug(r["name"]): (r["name"], r.get("count"))
                  for r in body.get(name, [])}
        known = {k: v[0] for k, v in wanted.items()}
        for top in look.rows_on(page):
            hit = look.match_name(look.read_name(page, top), known)
            if hit is None:
                continue
            label, count = wanted[hit[0]]
            chars = expected(count)
            glyphs = look.count_glyphs(page, top)
            if not chars or len(glyphs) != len(chars):
                say(f"{name} {label}: {len(glyphs)} glyph(s) for {chars!r}, skipped")
                continue
            kept = 0
            for char, glyph in zip(chars, glyphs):
                if ts.templates.get(char):
                    c, score = digits.TemplateSet({char: ts.templates[char]}).classify(glyph.image)
                    if score >= DUPLICATE:
                        continue
                ts.add(char, glyph.image)
                kept += 1
            say(f"{name} {label}: {chars!r}, {kept} new glyph(s)")
    ts.save(out)
    return ts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--labels", type=Path, default=FIXTURE / "labels.json")
    ap.add_argument("--pages", nargs="*", default=list(EYE_CHECKED))
    ap.add_argument("--out", type=Path, default=look.TEMPLATE_ROOT / "linux")
    args = ap.parse_args(argv)
    if not look.tesseract():
        print("tesseract is not on PATH: the rows' names cannot be read", file=sys.stderr)
        return 2
    ts = cut(args.labels, args.pages, args.out)
    print(f"{sum(len(v) for v in ts.templates.values())} template(s) for "
          f"{''.join(ts.chars)} in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
