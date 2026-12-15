"""ROADMAP WN10: the inventory read without the vision model (act/inventory_look),
look-only. Names by tesseract + the closest known name, counts by digit
templates of the outlined font, on the 14 Dec Linux pages and the 2 and 12 Oct
fixtures."""
from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.act import inventory_look as look

REPO = Path(hivemind.__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures" / "inventory"
LINUX = FIXTURES / "linux-20261214"
LABELS = json.loads((LINUX / "labels.json").read_text(encoding="utf-8"))["pages"]

needs_tesseract = pytest.mark.skipif(not look.tesseract(), reason="tesseract is not on PATH")

# THE ROWS CHECKED BY EYE: labels.json `_note` for page-00 and page-03 (its
# Sticker Book and Beequip Case are buttons above the list, not rows; Sprinkler
# Builder draws no count; Blue Extract and Treat are cut by the page's edge),
# and the 2 and 12 Oct fixtures, checked by eye on 15 Dec for this test.
EYE = {
    LINUX / "page-00.png": {
        "Ticket": "83", "Gumdrops": "1063", "Stinger": "134",
        "Micro-Converter": "15/15", "Honeysuckle": "136", "Jelly Beans": "55/100",
        "Red Extract": "104"},
    LINUX / "page-03.png": {
        "Atomic Treat": "1", "Sunflower Seed": "6964", "Strawberry": "10871",
        "Pineapple": "9958", "Blueberry": "8786", "Bitterberry": "1209",
        "Neonberry": "137", "Moon Charm": "10"},
    FIXTURES / "page-20261002-220224-01.png": {
        "Honeysuckle": "1", "Whirligig": "1/100", "Field Dice": "4",
        "Smooth Dice": "1", "Jelly Beans": "21/100", "Red Extract": "6",
        "Blue Extract": "54", "Glitter": "18", "Glue": "9"},
    FIXTURES / "page-20261012-221846-00.png": {
        "Ticket": "305", "Gumdrops": "24", "Coconut": "3/500", "Stinger": "87",
        "Micro-Converter": "1/15", "Whirligig": "2/100", "Field Dice": "14"},
}


def _said(row) -> str | None:
    if row.count is None:
        return None
    return f"{row.count}/{row.cap}" if row.cap is not None else str(row.count)


@pytest.fixture(scope="module")
def templates():
    ts = look.load_templates()
    assert ts is not None, "data/templates/inventory_digits/linux is missing"
    return ts


def test_the_linux_template_set_covers_every_digit_the_x_and_the_slash(templates):
    assert set(templates.chars) == set("0123456789x/")


@needs_tesseract
@pytest.mark.parametrize("path", sorted(EYE), ids=lambda p: p.name)
def test_every_eye_checked_row_is_named_and_counted_right(path, templates):
    page = cv2.imread(str(path))
    rows = {r.name: r for r in look.read_page(page, look.known_names(), templates)}
    for name, count in EYE[path].items():
        assert name in rows, f"{path.name}: no row named {name!r} ({sorted(rows)})"
        assert _said(rows[name]) == count, (path.name, name, rows[name])


@needs_tesseract
def test_the_other_pages_are_reported_not_failed(templates, capsys):
    """page-01, -02, -04, -05 and -06 are labelled by the model, not by eye:
    a disagreement is said, never failed. MEASURED 15 Dec: every one is the
    label's (Jelly Beans '55' for a drawn 55/100; Paper Planter '143' where a
    pointer covers no digit of 43/100; the bee jellies '0' where no count is
    drawn; page-05's 'Name' rows)."""
    known = look.known_names()
    for name in ("page-01.png", "page-02.png", "page-04.png", "page-05.png", "page-06.png"):
        want = {r["name"]: r["count"] for r in LABELS[name]}
        rows = look.read_page(cv2.imread(str(LINUX / name)), known, templates)
        named = [r for r in rows if r.name in want]
        right = [r for r in named if _said(r) == want[r.name]]
        print(f"{name}: {len(rows)} rows, {len(named)} named as labelled, "
              f"{len(right)} counts as labelled")
        for r in named:
            if _said(r) != want[r.name]:
                print(f"  label maybe wrong: {r.name} read {_said(r)!r} ({r.why or r.text}),"
                      f" labelled {want[r.name]!r}")
    assert "page-06.png" in capsys.readouterr().out


@needs_tesseract
def test_a_misread_name_is_mended_and_junk_is_no_name():
    known = look.known_names()
    assert look.match_name("Madgic Bean", known)[1] == "Magic Bean"
    assert look.match_name("Atoaic Treat", known)[1] == "Atomic Treat"
    assert look.match_name("Blue E;ract", known)[1] == "Blue Extract"
    assert look.match_name("Ineroascene wrar hond with m", known) is None
    assert look.match_name("", known) is None


def test_a_glyph_not_clear_of_the_next_character_is_unsure(templates):
    """MEASURED: a set with no 9 read 9958 as 'x6658' at a margin of 0.03; a
    count with such a glyph is None, never a wrong number."""
    page = cv2.imread(str(LINUX / "page-03.png"))
    no_nine = look.digits.TemplateSet(
        {c: v for c, v in templates.templates.items() if c != "9"})
    top = 357                                   # Pineapple x9958
    count, _cap, text, why = look.read_count(page, top, no_nine)
    assert count is None and "?" in text and why


@needs_tesseract
def test_overlapping_pages_that_agree_give_one_count(templates):
    pages = [cv2.imread(str(LINUX / n)) for n in ("page-03.png", "page-04.png")]
    got = look.read_pages(pages, look.known_names(), templates)
    assert got.pages == 2
    assert got.counts["bitterberry"] == 1209 and got.counts["moon_charm"] == 10
    assert got.counts["white_balloon"] == 1 and got.caps["white_balloon"] == 25
    assert not got.unsure, got.unsure


def test_overlapping_pages_that_disagree_are_said_unsure(monkeypatch, templates):
    reads = iter([[look.Row(top=7, name="Glue", key="glue", count=23)],
                  [look.Row(top=7, name="Glue", key="glue", count=28)]])
    monkeypatch.setattr(look, "read_page", lambda *a, **k: next(reads))
    page = np.zeros((10, 10, 3), np.uint8)
    got = look.read_pages([page, page], {}, templates, run=lambda *a, **k: None)
    assert "glue" not in got.counts
    assert got.unsure == ["Glue: pages disagree (23, 28)"]


def test_no_tesseract_skips_cleanly(monkeypatch, templates):
    monkeypatch.setattr(look, "tesseract", lambda: None)
    got = look.read_pages([cv2.imread(str(LINUX / "page-00.png"))], None, templates)
    assert got.counts == {} and "tesseract" in got.reason
    assert got.describe().startswith("inventory (no model, look-only): not read")
    assert "tesseract" in look.ready()


def test_tesseract_that_cannot_run_names_nothing(templates):
    def broken(*_a, **_k):
        raise OSError("no tesseract")
    rows = look.read_page(cv2.imread(str(LINUX / "page-00.png")), look.known_names(),
                          templates, run=broken)
    assert rows and all(r.name is None for r in rows)
    assert any(r.count == 83 for r in rows)    # the counts need no tesseract


def test_the_said_line():
    got = look.LookRead(counts={"tickets": 83, "micro_converter": 15},
                        caps={"micro_converter": 15},
                        labels={"tickets": "Ticket", "micro_converter": "Micro-Converter"},
                        unsure=["a row read 'zz'"], pages=7)
    assert got.describe() == ("inventory (no model, look-only): Ticket x83, "
                              "Micro-Converter 15/15; 1 row unsure (7 pages)")


# ---- the wiring: look-only ---------------------------------------------------

def _farm() -> str:
    return (REPO / "scripts" / "run_farm.py").read_text(encoding="utf-8")


def _body(src: str, name: str) -> str:
    start = src.index(f"def {name}(")
    indent = len(src[:start]) - len(src[:start].rstrip(" "))
    nxt = re.compile(r"\n {%d}def \w+\(" % indent).search(src, start + 1)
    return src[start:nxt.start() if nxt else len(src)]


def test_it_is_look_only_by_its_switch():
    assert look.NO_MODEL_INVENTORY_LIVE is False


def test_run_farm_reads_without_the_model_only_behind_the_same_gate():
    src = _farm()
    due = _body(src, "inventory_due")
    gate = due.index("if not model.available():")
    assert "inventory_look.ready()" in due[gate:]
    assert 'inventory_read["no_model"] = True' in due[gate:]
    reader = _body(src, "read_the_inventory")
    assert reader.index('if inventory_read.get("no_model"):') < reader.index(
        "inventory_mod.read_inventory(")


def test_the_look_feeds_no_gate_purchase_or_decision():
    body = _body(_farm(), "look_at_the_inventory")
    assert "inventory_look.read_menu(" in body and ".describe()" in body
    for fed in ("inventory_mod.write(", "inventory_tried(", "note_try(", "goals_watch",
                "itemreport", "the_stash", "INVENTORY_FILE", "buy", "use_item"):
        assert fed not in body, fed
    # it never raises into the run
    assert "except Exception" in body
    assert body.index("try:") < body.index("inventory_look.read_menu(")


def test_the_module_writes_nothing_but_kept_pages():
    src = (REPO / "src" / "hivemind" / "act" / "inventory_look.py").read_text(encoding="utf-8")
    for fed in ("inventory.write(", "note_try(", "write_text(", "json.dump"):
        assert fed not in src, fed


@needs_tesseract
def test_read_menu_passes_the_open_test_and_says_the_pages(monkeypatch, tmp_path):
    """act/inventory's errand is stood in for: it asks for each page's words
    (its open test needs two inventory names), then hands the pages over."""
    from hivemind.act import inventory
    from hivemind.vision import inventory as inv
    pages = [cv2.imread(str(LINUX / n)) for n in ("page-00.png", "page-03.png")]

    def errand(vin, frames, ask, *, menu, count, keep_dir, **_k):
        words = [ask(p, menu.transcribe) for p in pages]
        assert all(inv.looks_like_inventory(w) for w in words), words
        result = inventory.InventoryRead()
        count(list(zip(pages, words)), ask, print, result)
        result.ok = True
        assert keep_dir == tmp_path
        return result
    monkeypatch.setattr(inventory, "read_list", errand)
    seen = look.read_menu(None, None, keep_dir=tmp_path)
    line = seen.describe()
    assert line.startswith("inventory (no model, look-only): Ticket x83, ")
    assert "Micro-Converter 15/15" in line and "Strawberry x10871" in line
    assert line.endswith("(2 pages)")
    assert seen.menu.counts == {}               # nothing handed to the model's counts


def test_a_menu_not_read_is_said_with_its_reason():
    seen = look.LookOnlyRead(menu=SimpleNamespace(ok=False, reason="nothing opened"))
    assert seen.describe() == "inventory (no model, look-only): not read — nothing opened"
