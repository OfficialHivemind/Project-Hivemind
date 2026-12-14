#!/usr/bin/env python3
"""Where `vision/notice.notice()` spends a frame, and what its two dearest
parts would cost and find on a quarter-size frame. Numbers only: it changes
nothing and writes nothing (STATUS 2026-12-14 11:45, jobs J and K).

    notice_cost.py                 every part
    notice_cost.py --calls 50      how many timed calls

J  `notice.notice()` on the test's own 1920x1080 canvas: median, worst, and
   cProfile's table of where it goes.
K  on every 1920x1080 frame under tests/fixtures, full size against the same
   frame resized to 960x540 (a quarter of the pixels, INTER_AREA):
   nameplate   `nameplate.find_all`, the quarter run with every pixel
               constant of the module halved; a box is "the same" when its
               kind matches and its corners are within 4 frame px.
   coins HOG   `coins.candidates` (stage 1), the quarter run on the work
               image of the half frame; a candidate is "the same" when a
               full-size one lies within half its window side.
ponytail: the quarter runs halve constants from outside the module, so a
bar under 2x MIN_H tall is lost to rounding, not to the idea; the report
says how many full-size boxes were that small.
"""
from __future__ import annotations

import argparse
import cProfile
import pstats
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from hivemind.vision import coins, nameplate, notice  # noqa: E402

FULL = (1080, 1920)
HALVED = ("WORLD_TOP", "WORLD_BOTTOM", "WORLD_LEFT", "WORLD_RIGHT", "BRIDGE_PX",
          "MIN_H", "MAX_H", "MIN_W", "MAX_W", "LABEL_BELOW_HUD")


def timed(fn, calls: int) -> list[float]:
    fn()
    out = []
    for _ in range(calls):
        t = time.perf_counter()
        fn()
        out.append((time.perf_counter() - t) * 1000)
    return sorted(out)


def frames():
    for path in sorted((ROOT / "tests" / "fixtures").rglob("*")):
        if path.suffix.lower() not in (".png", ".jpg"):
            continue
        img = cv2.imread(str(path))
        if img is not None and img.shape[:2] == FULL:
            yield path, img


def part_j(calls: int) -> None:
    canvas = np.full((1080, 1920, 3), (90, 150, 70), np.uint8)
    for _ in range(3):
        notice.notice(canvas)
    t = timed(lambda: notice.notice(canvas), calls)
    print(f"J  notice.notice(), {calls} calls: median {statistics.median(t):.1f} ms, "
          f"worst {t[-1]:.1f}, best {t[0]:.1f}, 90th {t[int(len(t) * 0.9) - 1]:.1f}")
    prof = cProfile.Profile()
    prof.enable()
    for _ in range(20):
        notice.notice(canvas)
    prof.disable()
    stats = pstats.Stats(prof)
    total = stats.total_tt / 20 * 1000
    print(f"   cProfile, 20 calls, {total:.1f} ms a call (cumulative ms a call):")
    rows = []
    for (file, _line, name), (_cc, _nc, tt, ct, _callers) in stats.stats.items():
        rows.append((ct / 20 * 1000, tt / 20 * 1000, f"{Path(file).name}:{name}"))
    for ct, tt, name in sorted(rows, reverse=True)[:16]:
        print(f"   {ct:6.1f}  (own {tt:5.1f})  {name}")


def quarter_nameplates(img):
    """find_all on the half frame, pixel constants halved; boxes in frame px."""
    small = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    kept = {name: getattr(nameplate, name) for name in HALVED if hasattr(nameplate, name)}
    try:
        for name, value in kept.items():
            setattr(nameplate, name, max(1, int(round(value / 2))))
        found = nameplate.find_all(small)
    finally:
        for name, value in kept.items():
            setattr(nameplate, name, value)
    return small, [(p.x * 2, p.y * 2, p.w * 2, p.h * 2, p.kind) for p in found]


def part_k_nameplate(calls: int) -> None:
    canvas = np.full((1080, 1920, 3), (90, 150, 70), np.uint8)
    hsv = cv2.cvtColor(canvas, cv2.COLOR_BGR2HSV)
    small_hsv = cv2.cvtColor(cv2.resize(canvas, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2HSV)

    def rest(h):
        green = nameplate._band(h, nameplate.BAR_HUE, nameplate.BAR_MIN_SATURATION,
                                nameplate.BAR_MIN_VALUE).astype(np.uint8)
        white = (h[:, :, 2] >= nameplate.WHITE_MIN_VALUE) & (h[:, :, 1] <= nameplate.WHITE_MAX_SATURATION)
        bridged = cv2.morphologyEx(green, cv2.MORPH_CLOSE,
                                   np.ones((1, nameplate.BRIDGE_PX), np.uint8))
        cv2.connectedComponentsWithStats(bridged, 8)
        return white

    def white_only(h):
        return (h[:, :, 2] >= nameplate.WHITE_MIN_VALUE) & (h[:, :, 1] <= nameplate.WHITE_MAX_SATURATION)

    for label, h in (("1920x1080", hsv), ("960x540", small_hsv)):
        a = timed(lambda: nameplate.find_all(canvas if h is hsv else canvas[::2, ::2]), calls)
        b = timed(lambda: rest(h), calls)
        c = timed(lambda: white_only(h), calls)
        print(f"K1 {label}: find_all {statistics.median(a):.1f} ms; green + white + close + "
              f"components {statistics.median(b):.1f} ms, of it the white mask "
              f"{statistics.median(c):.1f} ms (medians of {calls})")
    n = full_boxes = same = lost = extra = tiny = 0
    for _path, img in frames():
        n += 1
        full = [(p.x, p.y, p.w, p.h, p.kind) for p in nameplate.find_all(img)]
        _small, quarter = quarter_nameplates(img)
        left = list(quarter)
        for box in full:
            full_boxes += 1
            tiny += box[3] < 2 * nameplate.MIN_H
            hit = next((q for q in left if q[4] == box[4]
                        and all(abs(q[i] - box[i]) <= 4 for i in range(4))), None)
            if hit is None:
                lost += 1
            else:
                same += 1
                left.remove(hit)
        extra += len(left)
    print(f"K1 boxes on {n} fixture frames: full size finds {full_boxes}; the quarter frame finds "
          f"{same} the same, loses {lost}, adds {extra} of its own ({tiny} full-size boxes "
          f"are under {2 * nameplate.MIN_H} px tall)")


def part_k_coins(calls: int) -> None:
    m = coins.model()
    if m is None:
        print(f"K2 the coin model did not load: {coins.model_error()}")
        return
    canvas = np.full((1080, 1920, 3), (90, 150, 70), np.uint8)
    work = coins.work_image(canvas)
    half = cv2.resize(canvas, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    work_half = coins.work_image(half)
    a = timed(lambda: coins.candidates(work, m, 1920, 1080), calls)
    b = timed(lambda: coins.candidates(work_half, m, 960, 540), calls)
    print(f"K2 coins.candidates (HOG stage 1): work image {work.shape[1]}x{work.shape[0]} "
          f"{statistics.median(a):.1f} ms; from the quarter frame {work_half.shape[1]}x"
          f"{work_half.shape[0]} {statistics.median(b):.1f} ms (medians of {calls})")
    n = total = same = lost = extra = with_any = 0
    for _path, img in frames():
        n += 1
        full = coins.candidates(coins.work_image(img), m, 1920, 1080)
        small = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        quarter = [(cx * 2, cy * 2, side * 2, score) for cx, cy, side, score
                   in coins.candidates(coins.work_image(small), m, 960, 540)]
        with_any += bool(full)
        left = list(quarter)
        for cx, cy, side, _score in full:
            total += 1
            hit = next((q for q in left
                        if abs(q[0] - cx) <= side / 2 and abs(q[1] - cy) <= side / 2), None)
            if hit is None:
                lost += 1
            else:
                same += 1
                left.remove(hit)
        extra += len(left)
    print(f"K2 candidates on {n} fixture frames ({with_any} with any): full size finds {total}; "
          f"the quarter frame finds {same} the same, loses {lost}, adds {extra} of its own")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--calls", type=int, default=50)
    args = ap.parse_args(argv)
    print(f"opencv {cv2.__version__}, {cv2.getNumThreads()} threads, OpenCL {cv2.ocl.useOpenCL()}")
    part_j(args.calls)
    part_k_nameplate(args.calls)
    part_k_coins(args.calls)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
