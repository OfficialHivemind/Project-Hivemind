"""SMALL PICTURES OF WHAT A READER COULD NOT READ, kept for labelling later
(ROADMAP T1, owner T15: active learning).

WHY. A reader that says "unsure" -- an inventory row whose name or count did
not match, a HUD counter that did not parse, a bee-menu row whose two reads
disagree -- is the most useful thing to label: it is exactly where the reader
is weak. Until now the guess and the reason were said in a log line and the
picture was gone. `keep` writes THE CROP the reader looked at (never the
whole frame) as a PNG, and a line beside it, under var/unsure/<reader>/:

    <id>.png         the crop, as the reader saw it
    queue.jsonl      {"id", "time", "reader", "guess", "why", "box",
                      "frame_shape", "file"} one line per kept crop

tools/label_unsure.py lists the queue and moves a labelled crop into a
fixtures folder (labels.json beside the pictures), or drops it.

OFF BY DEFAULT (setting learn.keep_unsure): run_farm calls `configure` at
each attempt; while off, `keep` does nothing and returns False.

BOUNDED. MAX_PER_READER crops a reader and MAX_BYTES on disk in all, the
oldest dropped first; at most one crop a reader every MIN_GAP_S, so a reader
stuck on one bad screen cannot fill the disk; a crop already kept (same
pixels, by hash) is not kept again; telemetry/storage.frames_allowed is asked
before every write.

PRIVATE. On this PC only: nothing here sends anything. Only readers whose
crop cannot hold another player's name or the chat call it (the inventory
list, the HUD counters, the bee menu's rows) -- never the chat, the
leaderboard, the player list, name tags or the world round a token.

NEVER RAISES into the reader: any failure keeps nothing and returns False.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from pathlib import Path
from typing import Any

SETTING = "learn.keep_unsure"
DIR = "unsure"
QUEUE = "queue.jsonl"
MAX_PER_READER = 200
MAX_BYTES = 50 * 1024 * 1024
MIN_GAP_S = 10.0

ENABLED = False
ROOT: Path | None = None            # None: var/unsure (datapaths)

_lock = threading.Lock()
_last: dict[str, float] = {}        # reader -> monotonic time of its last keep


def configure(enabled: bool, root: str | Path | None = None) -> None:
    """The switch, set from the setting at each attempt (run_farm)."""
    global ENABLED, ROOT
    ENABLED = bool(enabled)
    if root is not None:
        ROOT = Path(root)


def root() -> Path:
    if ROOT is not None:
        return Path(ROOT)
    from ..datapaths import var
    return var(DIR)


def reader_slug(reader: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "_", str(reader or "").lower()).strip("_") or "reader"


def crop_id(crop) -> str:
    """12 hex characters of the crop's pixels and shape."""
    import numpy as np
    arr = np.ascontiguousarray(crop)
    h = hashlib.sha1(str(arr.shape).encode() + str(arr.dtype).encode())
    h.update(arr.tobytes())
    return h.hexdigest()[:12]


def _encode(crop) -> bytes | None:
    import cv2
    ok, buf = cv2.imencode(".png", crop)
    return buf.tobytes() if ok else None


def keep(reader: str, crop: Any, guess: str = "", why: str = "", *,
         box=None, frame_shape=None, clock=time.monotonic, now=time.time) -> bool:
    """Keep `crop` (a small image array) for labelling: True when written.
    `guess` is what the reader read (or ""), `why` why it was unsure, `box`
    the crop's (x, y, w, h) in its frame when known. Never raises."""
    if not ENABLED:
        return False
    try:
        with _lock:
            return _keep(reader, crop, guess, why, box, frame_shape, clock, now)
    except Exception:
        return False


def _keep(reader, crop, guess, why, box, frame_shape, clock, now) -> bool:
    if crop is None or getattr(crop, "size", 0) == 0:
        return False
    slug = reader_slug(reader)
    t = clock()
    last = _last.get(slug)
    if last is not None and t - last < MIN_GAP_S:
        return False
    base = root()
    folder = base / slug
    cid = crop_id(crop)
    png = folder / f"{cid}.png"
    if png.exists():
        return False
    try:
        from . import storage
        if not storage.frames_allowed(base):
            return False
    except Exception:
        pass
    data = _encode(crop)
    if not data:
        return False
    folder.mkdir(parents=True, exist_ok=True)
    png.write_bytes(data)
    row = {"id": cid, "time": round(float(now()), 3), "reader": slug,
           "guess": str(guess or ""), "why": str(why or ""),
           "box": [int(v) for v in box] if box is not None else None,
           "frame_shape": [int(v) for v in frame_shape][:3] if frame_shape is not None else None,
           "file": png.name}
    with (folder / QUEUE).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    _last[slug] = t
    _cap(base, slug)
    return True


# ---- the queue ---------------------------------------------------------------

def read_queue(folder: Path) -> list[dict]:
    rows = []
    try:
        lines = (Path(folder) / QUEUE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("id"):
            rows.append(row)
    return rows


def _write_queue(folder: Path, rows: list[dict]) -> None:
    path = Path(folder) / QUEUE
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(path)


def entries(base: str | Path | None = None, reader: str | None = None) -> list[dict]:
    """Every kept crop, oldest first, each row with its "path"."""
    base = Path(base) if base is not None else root()
    out = []
    try:
        folders = sorted(p for p in base.iterdir() if p.is_dir())
    except OSError:
        return out
    for folder in folders:
        if reader is not None and folder.name != reader_slug(reader):
            continue
        for row in read_queue(folder):
            out.append({**row, "path": str(folder / row.get("file", f"{row['id']}.png"))})
    return sorted(out, key=lambda r: float(r.get("time") or 0.0))


def remove(base: str | Path | None, reader: str, cid: str) -> bool:
    """Take one crop out of the queue (its line and its picture)."""
    base = Path(base) if base is not None else root()
    folder = base / reader_slug(reader)
    rows = read_queue(folder)
    left = [r for r in rows if r.get("id") != cid]
    gone = [r for r in rows if r.get("id") == cid]
    for r in gone:
        try:
            (folder / r.get("file", f"{cid}.png")).unlink()
        except OSError:
            pass
    if gone:
        _write_queue(folder, left)
    return bool(gone)


def _size(base: Path) -> int:
    total = 0
    for p in base.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            pass
    return total


def _cap(base: Path, slug: str) -> None:
    """MAX_PER_READER for this reader, then MAX_BYTES in all: oldest first."""
    folder = base / slug
    rows = read_queue(folder)
    for r in rows[:max(0, len(rows) - MAX_PER_READER)]:
        remove(base, slug, r["id"])
    total = _size(base)
    if total <= MAX_BYTES:
        return
    for r in entries(base):
        if total <= MAX_BYTES:
            break
        try:
            total -= Path(r["path"]).stat().st_size
        except OSError:
            pass
        remove(base, r["reader"], r["id"])
