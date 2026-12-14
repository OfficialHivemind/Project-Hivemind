"""THE CAPTURE'S REAL FRAME RATE, measured at Start and said in one line
(ROADMAP 18c CS4, look-only).

Walks are timed: a walk is "hold W for the seconds N studs take", and those
seconds were measured on a PC showing the game at 240 frames a second. A slow
PC gets a different game underneath the same seconds. Nothing here changes a
walk; it says the number so a drifting walk has a reason on the first screen.

`grabs` is how often the capture hands a frame back; `fresh` is how many of
those differed from the one before (a still screen has few, which is not a
slow PC, so the warning goes by `grabs`).
"""
from __future__ import annotations

import time
from dataclasses import dataclass

MEASURE_S = 3.0
SLOW_FPS = 30.0
MEASURED_AT_FPS = 240
MAX_GRABS = 2000              # a capture that returns at once must still end


@dataclass
class Rate:
    grabs: int
    fresh: int
    seconds: float

    @property
    def fps(self) -> float:
        return self.grabs / self.seconds if self.seconds > 0 else 0.0

    @property
    def fresh_fps(self) -> float:
        return self.fresh / self.seconds if self.seconds > 0 else 0.0


def _mark(frame):
    """A cheap fingerprint of a frame: every 16th pixel each way."""
    try:
        return frame[::16, ::16].tobytes()
    except Exception:
        return None


def measure(capture, seconds: float = MEASURE_S, clock=time.monotonic) -> Rate:
    """Call `capture()` back to back for `seconds`. Frames that are None do
    not count. Never raises for a capture that does: that grab is skipped."""
    start = clock()
    grabs = fresh = calls = 0
    last = object()
    while clock() - start < seconds and calls < MAX_GRABS:
        calls += 1
        try:
            frame = capture()
        except Exception:
            continue
        if frame is None:
            continue
        grabs += 1
        mark = _mark(frame)
        if mark is None or mark != last:
            fresh += 1
        last = mark
    return Rate(grabs, fresh, max(clock() - start, 1e-9))


def line(rate: Rate) -> str:
    """One line for the start's log."""
    if rate.grabs == 0:
        return (f"capture: no frame in {rate.seconds:.0f} s, so its frame rate "
                f"was not measured")
    said = (f"capture: {rate.fps:.0f} frames a second over {rate.seconds:.0f} s "
            f"({rate.fresh_fps:.0f} of them new pictures)")
    if rate.fps < SLOW_FPS:
        said += (f" — walks are timed and were measured at {MEASURED_AT_FPS}: "
                 f"expect drift")
    return said


def field_line(rate: Rate) -> str:
    """The same measurement taken IN THE FIELD while the pattern walks (job
    N7, `--frame-rate-in-field`). There the scene moves every frame the game
    draws, so `fresh` is the game's own frame rate as this PC shows it, and
    the warning goes by it. At the start screen a Windows PC said "276 frames
    a second (17 of them new pictures)": 17 is a still screen or a slow game,
    and only this line can tell which."""
    if rate.grabs == 0:
        return (f"capture in the field: no frame in {rate.seconds:.0f} s, so "
                f"its frame rate was not measured")
    said = (f"capture in the field, the pattern walking: {rate.fps:.0f} frames "
            f"a second over {rate.seconds:.0f} s ({rate.fresh_fps:.0f} of them "
            f"new pictures)")
    if rate.fresh_fps < SLOW_FPS:
        said += (f" — under {SLOW_FPS:.0f} new pictures a second with the "
                 f"scene moving: the game is drawn slowly here; walks are "
                 f"timed and were measured at {MEASURED_AT_FPS}")
    return said
