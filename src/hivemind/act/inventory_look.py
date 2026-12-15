"""Reading the inventory's pages WITHOUT the vision model (ROADMAP WN10), look-only.

WHY. On a PC that cannot run the vision model, run_farm skipped the inventory
read entirely ("inventory: not read — the vision model is not available"), so
every gate that waits on a counted inventory waited for ever. This module
reads the same pages (act/inventory's crop of the list, 306 px wide) with
two model-free readers:

  * THE NAME, by tesseract (vision/beemenu's binary and language): the row's
    title band, NAME_BAND from the row's first marker, scaled x NAME_SCALE,
    one line (psm 7), then the closest KNOWN name (difflib, NAME_CUTOFF).
    MEASURED 15 Dec on 5 kept pages: 30 of 33 whole rows read right as they
    stand; the misses ('Madic Bean', 'Atoaic Treat', 'Blue E;ract' on a cut
    row) are one or two letters off a known name, and the match fixes them.
    A read like no known name is None, never a guess.
  * THE COUNT, by DIGIT TEMPLATES of the outlined font (the vision/digits
    method: TemplateSet, classify), not by tesseract -- MEASURED the same
    day, tesseract read 6 of 30 counts right (x83 -> 'x83 1', x134 -> '341',
    15/15 -> '551151'). The count is white with a black outline at the
    icon's foot: its white fill (FILL_V / FILL_S) separates every glyph
    cleanly (measured on all 7 Linux pages of 14 Dec), and the run is found
    from the right (counts are right-aligned on the icon). A count must read
    as "x<digits>" or "<digits>/<digits>" with every glyph over MIN_SCORE,
    or it is None (unsure).

LOOK-ONLY. What is read here is said, and kept with the pages, and goes
nowhere else: not into var/inventory.json, not into a goal, a purchase or a
use. NO_MODEL_INVENTORY_LIVE is the switch a later change turns on once
these reads have been checked against the model's on the same pages.

TEMPLATES are per client: data/templates/inventory_digits/<set>/ (index.json
+ PNGs, vision/digits.TemplateSet's format), cut by
tools/cut_inventory_digits.py from labelled pages. The Linux set is cut from
tests/fixtures/inventory/linux-20261214; a Windows client may draw the digits
at another size, so its set goes beside it (`windows/`) and every set found is
loaded together, as the HUD digits keep their Windows variants beside the
Linux ones.
"""
from __future__ import annotations

import difflib
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..datapaths import data, var
from ..vision import digits
from ..vision import inventory as inv

# LOOK-ONLY (ROADMAP WN10): False = the model-free read is said and kept, and
# feeds NO gate, purchase or decision. Turned on only by a later change, once
# its reads are checked against the model's.
NO_MODEL_INVENTORY_LIVE = False

TEMPLATE_ROOT = data("templates", "inventory_digits")

ROW_PITCH = inv.ITEM_ROW_PITCH         # 90 px between rows' first markers
# THE NAME BAND, from the row's first marker (x0, dy0, x1, dy1): MEASURED 15 Dec.
NAME_BAND = (100, -5, 300, 35)
NAME_SCALE = 3
NAME_CUTOFF = 0.8                      # 'madgic bean' ~ 'magic bean' 0.95
NAME_MARGIN = 0.05                     # the best name must beat the next by this
# THE COUNT BAND, from the row's first marker. MEASURED on the 14 Dec pages:
# the glyphs sit at y +53..+76 and x 41..93; the title panel's white edge
# starts at x 96, so the band stops short of it.
COUNT_BAND = (25, 35, 95, 80)
FILL_V, FILL_S = 235, 25               # the count's white fill (HSV)
MIN_GLYPH_H, MIN_GLYPH_AREA = 7, 6     # the small font's slash: 2 x 8 px, 8 lit
MIN_SCORE = 0.6
# AND CLEAR OF THE NEXT CHARACTER. MEASURED 15 Dec, templates cut from page-00
# alone (no 9 among them) read page-03's 6964 as 'x6664' and 9958 as 'x6658':
# the 9s scored 0.60 as a 6 and 0.57 as a 5, a margin of 0.03. Every glyph the
# full set reads right on the 7 pages clears the next character by 0.10 or more
# (the closest: a small-font 3 at 0.76 against 8 at 0.66).
MIN_MARGIN = 0.08
# The slash hangs ~4 px under the digits' foot and stands ~1.35 x their
# height; the "x" stands ~0.75 x. A glyph is in the count's run when its foot
# is within FOOT_SLACK of the run's and it is no more than GAP_SHARE of the
# digits' height from its right-hand neighbour.
FOOT_SLACK = (3, 6)                    # px above, px below the run's foot
GAP_SHARE = 0.6

# NAMES SEEN ON REAL PAGES that no knowledge file labels (14 Dec Linux pages
# and the 2 and 12 Oct fixtures): rows the read must still name.
SEEN_ON_PAGES = (
    "Honeysuckle", "Atomic Treat", "White Drive", "White Balloon",
    "Whirligig", "Bear Bee Jelly", "Cobalt Bee Jelly", "Crimson Bee Jelly",
    "Festive Bee Jelly", "Puppy Bee Jelly", "Tabby Bee Jelly",
)


@dataclass
class Row:
    top: int                     # the row's first marker, page coords
    read: str = ""               # tesseract's own words for the title
    name: str | None = None      # the known name it is closest to
    key: str | None = None       # that name's key ({key: label})
    text: str = ""               # the count's glyphs as read ('x83', '15/15')
    count: int | None = None
    cap: int | None = None
    why: str = ""                # why the count is None

    @property
    def unsure(self) -> bool:
        return self.name is None or self.count is None


@dataclass
class LookRead:
    """Every page's rows, and the counts per name across pages."""
    rows: list = field(default_factory=list)       # [Row] in page order
    counts: dict = field(default_factory=dict)     # {key: count}
    caps: dict = field(default_factory=dict)       # {key: cap}
    labels: dict = field(default_factory=dict)     # {key: label} of those read
    unsure: list = field(default_factory=list)     # rows not believed, said
    pages: int = 0
    reason: str = ""

    def describe(self) -> str:
        """The look-only line: "inventory (no model, look-only): Ticket x83,
        Micro-Converter 15/15, ...; 2 rows unsure"."""
        if self.reason:
            return f"inventory (no model, look-only): not read — {self.reason}"
        got = ", ".join(
            f"{self.labels.get(k, k)} {self.counts[k]}/{self.caps[k]}" if k in self.caps
            else f"{self.labels.get(k, k)} x{self.counts[k]}"
            for k in self.counts)
        n = len(self.unsure)
        return ("inventory (no model, look-only): " + (got or "no count read")
                + f"; {n} row{'' if n == 1 else 's'} unsure"
                + f" ({self.pages} page{'' if self.pages == 1 else 's'})")


# ---- names -------------------------------------------------------------

def _slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def _letters(text) -> str:
    return re.sub(r"[^a-z0-9 ]", "", " ".join(str(text or "").lower().split())).strip()


def known_names(labels: dict | None = None) -> dict:
    """{key: label} the bot knows by name: the consumables and rare drops
    (data/knowledge), SEEN_ON_PAGES, and `labels` (the goal materials, as
    run_farm passes them) over all of them."""
    out = {_slug(n): n for n in SEEN_ON_PAGES}
    try:
        import yaml
        for name in ("consumables.yaml", "rare_drops.yaml"):
            body = yaml.safe_load(data("knowledge", name).read_text(encoding="utf-8")) or {}
            for k, v in (body.get("items") or {}).items():
                out[str(k)] = str((v or {}).get("label") or k)
    except Exception:
        pass
    out.update({str(k): str(v) for k, v in (labels or {}).items()})
    return out


def match_name(text, known: dict) -> tuple[str, str] | None:
    """(key, label) of the known name `text` is closest to, or None when
    none is NAME_CUTOFF alike or two are within NAME_MARGIN of each other."""
    got = _letters(text)
    if not got:
        return None
    scored = {}
    for key, label in known.items():
        want = _letters(label)
        if want:
            score = difflib.SequenceMatcher(None, got, want).ratio()
            if score > scored.get(want, (0.0,))[0]:
                scored[want] = (score, key, label)
    ranked = sorted(scored.values(), reverse=True)
    if not ranked or ranked[0][0] < NAME_CUTOFF:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < NAME_MARGIN:
        return None
    return ranked[0][1], ranked[0][2]


def tesseract() -> str | None:
    """The tesseract binary vision/beemenu runs, if it is on this PC."""
    from ..vision.beemenu import TESSERACT
    return shutil.which(TESSERACT)


def read_name(page, top: int, run=None) -> str:
    """Tesseract's words for a row's title, "" when cut by the page's edge
    or tesseract cannot run."""
    import cv2
    from ..vision.beemenu import LANGUAGE, TESSERACT
    x0, dy0, x1, dy1 = NAME_BAND
    if page is None or top + dy0 < 0 or top + dy1 > page.shape[0]:
        return ""
    grey = cv2.cvtColor(np.ascontiguousarray(page[top + dy0:top + dy1, x0:x1, :3]),
                        cv2.COLOR_BGR2GRAY)
    big = cv2.resize(grey, None, fx=NAME_SCALE, fy=NAME_SCALE,
                     interpolation=cv2.INTER_CUBIC)
    ok, png = cv2.imencode(".png", big)
    if not ok:
        return ""
    try:
        out = (run or subprocess.run)(
            [TESSERACT, "stdin", "stdout", "-l", LANGUAGE, "--psm", "7"],
            input=png.tobytes(), capture_output=True, timeout=10.0)
    except (OSError, subprocess.SubprocessError):
        return ""
    raw = out.stdout
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
    return " ".join(text.split())


# ---- rows --------------------------------------------------------------

def rows_on(page) -> list[int]:
    """Every row's first marker on a page, snapped to one 90 px grid: a row
    cut by the top edge shows its markers from the edge down (page-01's
    first row at 12 is really at 7), and a stray block above the first whole
    row falls onto it and goes."""
    tops, last = [], None
    for mark in inv.item_rows(page):
        if last is None or mark - last > 30:
            tops.append(int(mark))
        last = mark
    if not tops:
        return []
    phase = int(np.median([t % ROW_PITCH for t in tops[1:] or tops]))
    return sorted({phase + ROW_PITCH * round((t - phase) / ROW_PITCH) for t in tops})


# ---- counts ------------------------------------------------------------

def count_glyphs(page, top: int) -> list:
    """The count's glyphs on a row's icon, left to right (vision/digits.Glyph,
    page coords), or [] when none is drawn or the band is off the page."""
    import cv2
    x0, dy0, x1, dy1 = COUNT_BAND
    if page is None or top + dy0 < 0 or top + dy1 > page.shape[0]:
        return []
    crop = np.ascontiguousarray(page[top + dy0:top + dy1, x0:x1, :3])
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 2] >= FILL_V) & (hsv[..., 1] <= FILL_S)).astype(np.uint8) * 255
    n, _lbl, stats, _c = cv2.connectedComponentsWithStats(mask, 8)
    boxes = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        if (h >= MIN_GLYPH_H and area >= MIN_GLYPH_AREA and x + w < mask.shape[1] - 1
                and y > 0 and w < h * 1.5):
            boxes.append((x, y, w, h))
    if not boxes:
        return []
    boxes.sort()
    # FROM THE RIGHT: the count is right-aligned on the icon's foot
    anchor = boxes[-1]
    foot, height = anchor[1] + anchor[3], anchor[3]
    run = [anchor]
    for box in reversed(boxes[:-1]):
        x, y, w, h = box
        if x + w > run[-1][0] + 1:
            continue                       # overlaps the glyph to its right
        if not (foot - FOOT_SLACK[0] <= y + h <= foot + FOOT_SLACK[1]):
            continue
        if run[-1][0] - (x + w) > max(4.0, GAP_SHARE * height):
            break
        run.append(box)
    out = []
    for x, y, w, h in reversed(run):
        out.append(digits.Glyph(x0 + x, top + dy0 + y, w, h,
                                mask[y:y + h, x:x + w].copy()))
    return out


def load_templates(root: Path | None = None) -> digits.TemplateSet | None:
    """Every template set under `root` (linux/, windows/, ...) as one, or
    None when there is none."""
    root = Path(root or TEMPLATE_ROOT)
    merged = digits.TemplateSet()
    try:
        sets = sorted(p for p in root.iterdir() if (p / "index.json").is_file())
    except OSError:
        return None
    for folder in sets:
        for char, variants in digits.TemplateSet.load(folder).templates.items():
            merged.templates.setdefault(char, []).extend(variants)
    return merged if merged.templates else None


def classify(templates, glyph) -> tuple[str, float, float]:
    """(char, score, margin over the best OTHER character)."""
    best = {}
    for char, variants in templates.templates.items():
        best[char] = digits.TemplateSet({char: variants}).classify(glyph)[1]
    ranked = sorted(best.items(), key=lambda kv: -kv[1])
    if not ranked:
        return "?", -1.0, 0.0
    second = ranked[1][1] if len(ranked) > 1 else -1.0
    return ranked[0][0], ranked[0][1], ranked[0][1] - second


_COUNT = re.compile(r"x(\d+)")
_CAPPED = re.compile(r"(\d+)/(\d+)")


def read_count(page, top: int, templates) -> tuple:
    """(count, cap, text, why) of a row's icon: count None with `why` when
    no count is drawn, a glyph is unsure, or the shape is not "x<digits>" or
    "<digits>/<digits>"."""
    glyphs = count_glyphs(page, top)
    if not glyphs:
        return None, None, "", "no count drawn"
    chars, worst = [], 1.0
    # right to left, stopping at the "x" -- a cursor or the icon's own white
    # to its left is not the count's
    for g in reversed(glyphs):
        c, score, margin = classify(templates, g.image)
        worst = min(worst, score)
        sure = score >= MIN_SCORE and margin >= MIN_MARGIN
        chars.append(c if sure else "?")
        if c == "x" and sure:
            break
    text = "".join(reversed(chars))
    if "?" in text:
        # a leading unknown beside a capped read is the icon, not the count
        found = _CAPPED.search(text)
        if found and "?" not in text[found.start():]:
            text = text[found.start():]
        else:
            return None, None, text, f"a glyph was unsure (lowest {worst:.2f})"
    whole = _COUNT.fullmatch(text)
    if whole:
        return int(whole.group(1)), None, text, ""
    capped = _CAPPED.fullmatch(text)
    if capped:
        return int(capped.group(1)), int(capped.group(2)), text, ""
    return None, None, text, "not shaped like a count"


# ---- pages -------------------------------------------------------------

def read_page(page, known: dict, templates, run=None) -> list:
    """[Row] for every row on a page whose title band is on it."""
    out = []
    for top in rows_on(page):
        if top + NAME_BAND[1] < 0 or top + NAME_BAND[3] > page.shape[0]:
            continue                       # a row cut by the page's edge
        row = Row(top=top, read=read_name(page, top, run))
        hit = match_name(row.read, known)
        if hit:
            row.key, row.name = hit
        if templates is not None:
            row.count, row.cap, row.text, row.why = read_count(page, top, templates)
        else:
            row.why = "no digit templates"
        out.append(row)
    return out


def band_box(page, top: int, band) -> tuple[int, int, int, int] | None:
    """(x, y, w, h) of a row's band on the page, or None when off it."""
    x0, dy0, x1, dy1 = band
    if page is None or top + dy0 < 0 or top + dy1 > page.shape[0]:
        return None
    return x0, top + dy0, x1 - x0, dy1 - dy0


def keep_unsure(page, row: Row, part: str) -> bool:
    """ROADMAP T1: an unsure row's title band ("name") or count band
    ("count") -- never the page -- to telemetry/unsure, which keeps it only
    while learn.keep_unsure is on. The inventory list holds item names and
    counts only: no player's name, no chat. Never raises."""
    try:
        from ..telemetry import unsure
        if not unsure.ENABLED:
            return False
        box = band_box(page, row.top, NAME_BAND if part == "name" else COUNT_BAND)
        if box is None:
            return False
        x, y, w, h = box
        crop = np.ascontiguousarray(page[y:y + h, x:x + w, :3])
        if part == "name":
            return unsure.keep("inventory_name", crop, row.read,
                               "no known name is close enough", box=box,
                               frame_shape=page.shape)
        return unsure.keep("inventory_count", crop, row.text, row.why,
                           box=box, frame_shape=page.shape)
    except Exception:
        return False


def read_pages(pages, known: dict | None = None, templates=None, run=None) -> LookRead:
    """The pages' rows, and one count per name: a name read on two pages
    (they overlap) is believed when its counts agree, and said unsure when
    they do not."""
    result = LookRead()
    known = known_names() if known is None else known
    if templates is None:
        templates = load_templates()
    if not tesseract() and run is None:
        result.reason = "tesseract is not on this PC"
        return result
    if templates is None:
        result.reason = f"no digit templates under {TEMPLATE_ROOT}"
        return result
    seen: dict = {}
    for page in pages:
        if page is None:
            continue
        result.pages += 1
        for row in read_page(page, known, templates, run):
            result.rows.append(row)
            if row.key is None:
                result.unsure.append(f"a row read {row.read!r}")
                keep_unsure(page, row, "name")
                continue
            result.labels[row.key] = row.name
            if row.count is None:
                if row.why != "no count drawn":
                    result.unsure.append(f"{row.name}: {row.why}")
                    keep_unsure(page, row, "count")
                continue
            seen.setdefault(row.key, []).append((row.count, row.cap))
    for key, reads in seen.items():
        if len(set(reads)) == 1:
            result.counts[key] = reads[0][0]
            if reads[0][1] is not None:
                result.caps[key] = reads[0][1]
        else:
            result.unsure.append(f"{result.labels[key]}: pages disagree "
                                 f"({', '.join(str(c) for c, _ in reads)})")
    return result


def page_words(page, known: dict | None = None, run=None) -> str:
    """The names a page shows, one a line -- what act/inventory's open test
    (vision/inventory.looks_like_inventory) reads in place of the model's
    transcription. It stops once that test passes: each title is one
    tesseract run (~0.3 s on Windows), and this is called on every page
    while the menu is open; read_pages reads every row after it shuts."""
    known = known_names() if known is None else known
    names = []
    for top in rows_on(page):
        hit = match_name(read_name(page, top, run), known)
        if hit:
            names.append(hit[1])
            if inv.looks_like_inventory("\n".join(names)):
                break
    return "\n".join(names)


# ---- the menu ------------------------------------------------------------

KEEP_DIR = var("inventory_look")       # apart from var/inventory: its KEEP_READS are the model's


@dataclass
class LookOnlyRead:
    """act/inventory's errand result (`menu`: open, pages, close) and what
    this module read off its pages (`look`)."""
    menu: object = None
    look: LookRead | None = None

    def describe(self) -> str:
        if self.look is not None and getattr(self.menu, "ok", False):
            return self.look.describe()
        why = getattr(self.menu, "reason", "") or "the menu was not read"
        return f"inventory (no model, look-only): not read — {why}"


def ready() -> str:
    """'' when this PC can read the pages without the model, else why not."""
    if not tesseract():
        return "tesseract is not on this PC"
    if load_templates() is None:
        return f"no digit templates under {TEMPLATE_ROOT}"
    return ""


def read_menu(vin, frames, *, known: dict | None = None, on_note=None,
              keep_dir: Path | None = None, **kw) -> LookOnlyRead:
    """Open the inventory, picture every page and close it -- act/inventory's
    own errand and every one of its rules -- with tesseract's names in place
    of the model's transcription (its open test, looks_like_inventory, needs
    two inventory names on a page), then read the pages here. LOOK-ONLY: the
    result is returned to be said; nothing is written but the kept pages."""
    from . import inventory
    known = known_names() if known is None else known
    templates = load_templates()
    out = LookOnlyRead()

    def ask(image, _question):
        return page_words(image, known)

    def count(pages, _ask, _note, _result):
        out.look = read_pages([image for image, _t in pages], known, templates)

    out.menu = inventory.read_list(vin, frames, ask, menu=inventory.INVENTORY,
                                   count=count, on_note=on_note,
                                   keep_dir=keep_dir or KEEP_DIR, **kw)
    return out
