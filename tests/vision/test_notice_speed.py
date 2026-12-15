"""The live view's detectors were made cheaper; what they find must not change.

`vision/notice.notice` runs on every frame of the GUI's live view, whose
budget at 20 fps is 50 ms. MEASURED 2026-12-16 by the Windows Claude
(i5-14400, best / mean / worst of 5, three runs, scratchpad timing script):

                                 before                 after
    the test canvas              47-48 / 53-54 / 57-59  28-31 / 30-37 / 31-49
    3 real 1920x1080 fixtures    75-99 / 86-105 /       36-55 / 40-61 /
                                 93-110                 43-81

    per detector, real frames    health bars 34-37 -> 3-10, panel 8-9 -> 4-6,
                                 honeycomb 5-6 -> 2-4 (each converting on its
                                 own; notice now hands them one HSV frame)

Tokens (vision/coins: HOG 20-30 ms, then the coin network) were left alone:
cropping or rescaling its input moves its windows and changes what it finds.
It is most of what remains.

Three detectors were rewritten to do less work for the same answer:
nameplate.find_all (masks only where they can matter, labelling only the rows
with green), banner.find (one HSV conversion and one labelling instead of
three of each) and notice._hive_box (only its rows, counted by OpenCV), and
notice now converts the frame to HSV once for all of them.

THE PROOF IS HERE: the old code, copied verbatim below as `_old_*`, against
the new on every image under tests/fixtures -- the same nameplates (kind,
box and every measured share, exactly), the same panel and the same
honeycomb box, and the same `notice` answer as a whole with the old code
swapped back in.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.vision import banner, nameplate, notice

FIXTURES = Path(hivemind.__file__).resolve().parents[2] / "tests" / "fixtures"


def _frames():
    paths = sorted(p for p in FIXTURES.rglob("*")
                   if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    out = []
    for p in paths:
        im = cv2.imread(str(p))
        if im is not None and im.ndim == 3:
            out.append((p.relative_to(FIXTURES).as_posix(), im))
    return out


FRAMES = _frames()


@pytest.fixture(scope="module")
def frames():
    if not FRAMES:
        pytest.skip("no fixture frames on this machine")
    return FRAMES


# ---- the old code, verbatim (2026-12-16, before the speed-up) ----------------
def _old_find_all(frame, top=None, world_top=nameplate.WORLD_TOP, **_ignored):
    N = nameplate
    if frame is None or getattr(frame, "size", 0) == 0:
        return []
    bgr = frame[:, :, :3]
    H, W = bgr.shape[:2]
    if H < world_top + N.MIN_H or W < N.WORLD_LEFT + N.MIN_W:
        return []
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    green = N._band(hsv, N.BAR_HUE, N.BAR_MIN_SATURATION, N.BAR_MIN_VALUE).astype(np.uint8)
    green[:max(world_top, int(top or 0))] = 0
    green[N.WORLD_BOTTOM:] = 0
    green[:, :N.WORLD_LEFT] = 0
    green[:, N.WORLD_RIGHT:] = 0
    bridged = cv2.morphologyEx(green, cv2.MORPH_CLOSE, np.ones((1, N.BRIDGE_PX), np.uint8))
    if not cv2.countNonZero(bridged):
        return []

    white = (hsv[:, :, 2] >= N.WHITE_MIN_VALUE) & (hsv[:, :, 1] <= N.WHITE_MAX_SATURATION)
    pink = N._band(hsv, N.PINK_HUE, N.PINK_MIN_SATURATION, N.PINK_MIN_VALUE)
    tail = N._tail(hsv)

    count, labels, stats, _ = cv2.connectedComponentsWithStats(bridged, 8)
    found = []
    for i in range(1, count):
        x, y, w, hh, area = (int(q) for q in stats[i][:5])
        if hh < N.MIN_H or hh > N.MAX_H or w < N.MIN_W or w > N.MAX_W:
            continue
        if not (N.MIN_ASPECT <= w / hh <= N.MAX_ASPECT):
            continue
        comp = labels[y:y + hh, x:x + w] == i
        if comp.mean() < N.MIN_FILL:
            continue
        if comp[0].mean() < N.MIN_EDGE or comp[-1].mean() < N.MIN_EDGE:
            continue
        inside_white = float(white[y:y + hh, x:x + w].mean())
        if not (N.TEXT_MIN <= inside_white <= N.TEXT_MAX):
            continue
        inside_pink = float(pink[y:y + hh, x:x + w].mean())
        right = tail[y:y + hh, x + w:min(W, x + w + w // 2)]
        tail_frac = float(right.mean()) if right.size else 0.0
        extent = N._extent(white[y:y + hh, x:x + w], w)
        band_top = max(N.LABEL_BELOW_HUD, y - int(N.LABEL_BAND * hh))
        label = N._extent(white[band_top:max(band_top, y - 1), x:x + w], w)
        if inside_pink >= N.BLOOM_MIN_PINK:
            kind = "bloom"
        elif label < N.LABEL_MIN_EXTENT and extent >= N.PLANTER_MIN_TEXT_EXTENT:
            kind = "planter"
        else:
            kind = "mob"
        found.append(N.Nameplate(x, y, w, hh, kind=kind, text=inside_white,
                                 pink=inside_pink, tail=tail_frac,
                                 text_extent=round(extent, 3), label=round(label, 3)))
    return found


def _old_hive_box(frame, hsv=None):
    hsv = cv2.cvtColor(frame[:, :, :3], cv2.COLOR_BGR2HSV)
    lo, hi = notice.HIVE_YELLOW
    mask = cv2.inRange(hsv, np.array(lo), np.array(hi))
    mask[:170, :] = 0
    mask[900:, :] = 0
    count = int(mask.sum() // 255)
    if count < notice.HIVE_YELLOW_VISIBLE:
        return None
    count_blobs, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if count_blobs < 2:
        return None
    biggest = max(stats[1:count_blobs], key=lambda r: r[4])
    x, y, w, h, area = (int(v) for v in biggest[:5])
    if area < notice.HIVE_YELLOW_VISIBLE // 4:
        return None
    return {"kind": "landmark", "x": x, "y": y, "w": w, "h": h,
            "label": f"honeycomb yellow ({count // 1000}k px) — not "
                     f"necessarily our hive"}


def _old_panel_in(mask, frame_width, band=None):
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    best, best_area = None, 0
    for row in stats[1:count]:
        x, y, w, h, area = (int(v) for v in row[:5])
        if not banner._shaped(x, y, w, h, area, frame_width):
            continue
        if band is not None and not banner._prompt_like(band, x, y, w, h):
            continue
        if area > best_area:
            best, best_area = banner.Panel(x, y, w, h), area
    return best


def _old_joined(mask, frame_width, band):
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    x0, y0, x1, y1 = banner.SPLIT_REGION
    parts = [tuple(int(v) for v in row[:5]) for row in stats[1:count]
             if int(row[4]) >= banner.SPLIT_MIN_AREA
             and x0 <= int(row[0]) and int(row[0] + row[2]) <= x1
             and y0 <= int(row[1]) and int(row[1] + row[3]) <= y1]
    if len(parts) < 2:
        return None
    left = min(p[0] for p in parts)
    top = min(p[1] for p in parts)
    w = max(p[0] + p[2] for p in parts) - left
    h = max(p[1] + p[3] for p in parts) - top
    area = sum(p[4] for p in parts)
    if not banner._shaped(left, top, w, h, area, frame_width):
        return None
    if not banner._prompt_like(band, left, top, w, h):
        return None
    return banner.Panel(left, top, w, h)


def _old_trimmed(mask, frame_width, band):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    best, best_area = None, 0
    for i in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[i][:5])
        if area < banner.MIN_AREA:
            continue
        mine = labels[y:y + h, x:x + w] == i
        share = mine.sum(axis=1) / float(w)
        solid = np.flatnonzero(share >= banner.TRIM_FULL_SHARE)
        if solid.size == 0:
            continue
        top, bottom = int(solid[0]), int(solid[-1])
        while top > 0 and share[top - 1] >= banner.TRIM_EDGE_SHARE:
            top -= 1
        while bottom < h - 1 and share[bottom + 1] >= banner.TRIM_EDGE_SHARE:
            bottom += 1
        if top == 0 and bottom == h - 1:
            continue
        kept = mine[top:bottom + 1]
        cols = np.flatnonzero(kept.any(axis=0))
        px, py = x + int(cols[0]), y + top
        pw, ph = int(cols[-1] - cols[0]) + 1, bottom - top + 1
        kept_area = int(kept.sum())
        if ph < banner.TRIM_MIN_HEIGHT:
            continue
        if not banner._shaped(px, py, pw, ph, kept_area, frame_width):
            continue
        if not banner._prompt_like(band, px, py, pw, ph):
            continue
        if kept_area > best_area:
            best, best_area = banner.Panel(px, py, pw, ph), kept_area
    return best


def _old_banner_find(frame, hsv=None):
    if frame is None or frame.size == 0:
        return None
    band = frame[0:banner.SEARCH_HEIGHT, :, :3]
    if band.size == 0:
        return None
    blue_mask = banner.PANEL_BLUE.mask(band)
    blue = _old_panel_in(blue_mask, frame.shape[1], band)
    if blue is None:
        blue = _old_joined(blue_mask, frame.shape[1], band)
    if blue is None:
        blue = _old_trimmed(blue_mask, frame.shape[1], band)
    if blue is not None:
        return blue
    red = banner.PANEL_RED[0].mask(band) | banner.PANEL_RED[1].mask(band)
    found = _old_panel_in(red, frame.shape[1])
    return found if found is not None and banner._is_the_panels_box(found) else None


def _hsv(frame):
    return cv2.cvtColor(frame[:, :, :3], cv2.COLOR_BGR2HSV)


# ---- old against new, every fixture frame ----------------------------------------
@pytest.mark.parametrize("kw", [{}, {"world_top": 0}, {"top": 170}],
                         ids=["default", "world_top_0", "top_170"])
def test_the_nameplates_are_the_old_ones(frames, kw):
    seen = 0
    for name, im in frames:
        old = _old_find_all(im, **kw)
        assert nameplate.find_all(im, **kw) == old, name
        assert nameplate.find_all(im, hsv=_hsv(im), **kw) == old, name
        seen += len(old)
    # The comparison must have had bars to compare: the fixtures hold mobs,
    # Blooms and planters (commando, planters, threat...).
    assert seen > 0


def test_the_panel_is_the_old_one(frames):
    seen = 0
    for name, im in frames:
        old = _old_banner_find(im)
        assert banner.find(im) == old, name
        assert banner.find(im, hsv=_hsv(im)) == old, name
        seen += old is not None
    assert seen > 0


def test_the_honeycomb_box_is_the_old_one(frames):
    seen = 0
    for name, im in frames:
        old = _old_hive_box(im)
        assert notice._hive_box(im) == old, name
        assert notice._hive_box(im, _hsv(im)) == old, name
        seen += old is not None
    assert seen > 0


def test_notice_says_what_it_said_with_the_old_code(frames, monkeypatch):
    full_hd = [(n, im) for n, im in frames if im.shape[:2] == (1080, 1920)]
    if not full_hd:
        pytest.skip("no 1920x1080 fixture frames")
    new = {n: notice.notice(im) for n, im in full_hd}
    monkeypatch.setattr(nameplate, "find_all", _old_find_all)
    monkeypatch.setattr(banner, "find", _old_banner_find)
    monkeypatch.setattr(notice, "_hive_box", _old_hive_box)
    kinds = set()
    for n, im in full_hd:
        old = notice.notice(im)
        assert new[n] == old, n
        kinds |= {d["kind"] for d in old}
    assert {"token", "mob", "landmark"} <= kinds
