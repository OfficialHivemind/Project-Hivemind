"""`hivemind check-game`, and the window's "Test my setup": can Hivemind see
and control the game on this PC, before a farm is tried?

The first steps of scripts/verify_live.py, in plain words, for whoever
installed it: join, the picture's size, read Honey and Pollen, tap a walk key
and see the picture move, let go of every key, close the game. One PASS or
FAIL line a step; a FAIL names what to do and a debug bundle is made.

Nothing here farms. The only keys pressed are verify_live's own short bursts
(`burst_pairs`, which lives here now): W, and S when W shows no movement.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from ..datapaths import var

ROOT = Path(__file__).resolve().parents[3]
BUNDLE = ROOT / "scripts" / "debug_bundle.py"
# What a failed check leaves for the bundle (scripts/debug_bundle.pick).
LOG, FRAME = ("night", "check-game.log"), ("night", "check-game.png")
FARM_LOCK = ("night", "farm.lock")           # run_farm's SHELL_FARM_LOCK
KEPT_SESSION = ("night", "session.json")     # run_farm's KEPT_SESSION_FILE

BURST_FRAMES = 16
CHARACTER_BOX = (680, 420, 520, 580)   # zero flow lives here; exclude it
# HOW MUCH MORE THE PICTURE TRAVELS WITH A KEY HELD THAN WITH NONE.
# MEASURED live 2026-12-10 (nine joins; per-frame median flow outside the
# character at 72 captures a second, summed):
#   no key, 2.5 s, five times                      0.0 px, every frame
#   W or S held 1 s from the spawn point           8, 8, 15, 18 px
#   the same a few steps back from the hive        65-95 px
# The game took every key at once (flow above 0 from the frame the key went
# down to the frame it came up). What differs is the view: at spawn the camera
# faces the far honeycomb wall, so a real step shifts the picture little. The
# old per-frame mark (1.5 px, from a view with near ground in it) therefore
# failed a game that walks, six live runs in a row. The question this step
# answers is "does the game react to the keyboard", so: a held second against
# a still half second before it.
MOVED_PX = 4.0
HOLD_SECONDS = 1.0
KEY_TRIES = 3
STOP_FIRST = "the bot is running: press Stop in Hivemind first, then test again"


def flow_of(pairs: np.ndarray) -> float:
    """Median per-point displacement, in pixels. 0 when nothing is tracked."""
    if len(pairs) == 0:
        return 0.0
    return float(np.median(np.linalg.norm(pairs[:, 1, :] - pairs[:, 0, :], axis=1)))


def burst_pairs(inp, cap, key: str, frames: int = BURST_FRAMES) -> np.ndarray:
    """Hold a key, capture continuously, return consecutive-frame point pairs.

    Consecutive frames rather than first-vs-last: a long hold moves near-field
    features hundreds of pixels and the tracker loses them. Every pair here
    spans one frame interval, so they all share the same displacement -- which
    is exactly what the calibration needs.
    """
    from ..vision.flow import FlowTracker
    tracker = FlowTracker()
    collected: list[np.ndarray] = []
    cx, cy, cw, ch = CHARACTER_BOX

    captured = []
    try:
        inp.press(key)
        for _ in range(frames):
            captured.append(cap.capture())
            time.sleep(0.03)
    finally:
        inp.release(key)

    for index, frame in enumerate(captured):
        sample = tracker.update(frame)
        if sample is None or sample.pairs is None or index < 3:
            continue
        starts = sample.pairs[:, 0, :]
        on_character = ((starts[:, 0] >= cx) & (starts[:, 0] < cx + cw)
                        & (starts[:, 1] >= cy) & (starts[:, 1] < cy + ch))
        keep = sample.pairs[~on_character]
        if len(keep):
            collected.append(keep)
    time.sleep(0.6)
    return np.concatenate(collected) if collected else np.empty((0, 2, 2))


def travel(inp, cap, key: str, hold: float = HOLD_SECONDS, clock=time.monotonic) -> float:
    """Pixels the picture travels while `key` is held for `hold` seconds, over
    what it travels by itself in that time (MOVED_PX): the per-frame median
    flow outside the character, summed, less the still half second before."""
    from ..vision.flow import FlowTracker
    tracker = FlowTracker()
    cx, cy, cw, ch = CHARACTER_BOX

    def watch(seconds: float) -> float:
        total, end = 0.0, clock() + seconds
        while clock() < end:
            sample = tracker.update(cap.capture())
            if sample is None or sample.pairs is None or not len(sample.pairs):
                continue
            starts = sample.pairs[:, 0, :]
            on_character = ((starts[:, 0] >= cx) & (starts[:, 0] < cx + cw)
                            & (starts[:, 1] >= cy) & (starts[:, 1] < cy + ch))
            total += flow_of(sample.pairs[~on_character])
        return total

    tracker.update(cap.capture())
    still = watch(hold / 2) * 2
    inp.press(key)
    try:
        held = watch(hold)
    finally:
        inp.release(key)
    time.sleep(0.6)
    return max(0.0, held - still)


def blocker(settings) -> str:
    """Why the check may not start now, or '': a farm's kept game is up (two
    would fight for the keyboard), their own game, or memory."""
    from ..platform import current
    from .startcheck import blocker as start_blocker
    try:
        if current.kept.kept_session(var(*KEPT_SESSION),
                                     current.make_session().config_path) is not None:
            return STOP_FIRST
    except Exception:
        pass
    return start_blocker(settings)


def make_bundle() -> None:
    subprocess.run([sys.executable, str(BUNDLE)], cwd=str(ROOT), check=True,
                   capture_output=True, timeout=300)


def run(start=None, say=print, bundle=None, moved=None, settings=None,
        lock=None, blocked=None) -> int:
    """The check: 0 when every step passed, 1 otherwise. `start` is
    act/bootstrap.start, `bundle()` makes the debug bundle, `moved(inp, cap,
    key)` is the flow in px of one key burst; all passed in by the tests."""
    from ..files import take_lock
    from ..platform import current, lastserver
    from ..vision import digits
    from ..vision import screenstate as ss
    from ..world.settings import Settings

    lines: list[str] = []
    failed: list[str] = []

    def tell(text: str) -> None:
        lines.append(text)
        say(text)

    def step(name: str, ok: bool, detail: str, fix: str = "") -> bool:
        tell(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}"
             + (f" — {fix}" if fix and not ok else ""))
        if not ok:
            failed.append(name)
        return ok

    def done() -> int:
        tell("Your setup works: press Start to farm." if not failed else
             f"{len(failed)} step(s) failed: {', '.join(failed)}.")
        if failed:
            try:
                var(*LOG).parent.mkdir(parents=True, exist_ok=True)
                var(*LOG).write_text("\n".join(lines) + "\n", encoding="utf-8")
                (bundle or make_bundle)()
                say("A debug bundle was made in Hivemind's var/reports folder: send it "
                    "privately with your report (Settings > Help > Report a problem "
                    "says how).")
            except Exception as exc:
                say(f"The debug bundle could not be made ({exc}).")
        return 1 if failed else 0

    settings = settings or Settings()
    held = (lock or take_lock)(var(*FARM_LOCK))
    why = STOP_FIRST if held is None else (blocked or blocker)(settings)
    if why:
        step("Ready to test", False, why)
        return done()

    chosen = lastserver.target(settings.get("server.join"),
                               settings.get("server.link") or "",
                               settings.get("server.name") or "")
    # A SHARE LINK THAT FAILED IS NOT A PUBLIC JOIN ON WINDOWS (run_farm's own
    # rule, lastserver.LINK_DID_NOT_JOIN); forgotten, so the next try uses it.
    if chosen.link_failed and current.WINDOWS:
        lastserver.RECORD.unlink(missing_ok=True)
        step("Join the game", False, lastserver.LINK_DID_NOT_JOIN,
             "paste it in Settings > Server > Share link to join, then test again")
        return done()
    if start is None:
        from . import bootstrap
        start = bootstrap.start
    try:
        ready = start(private=not chosen.public, server=chosen.server,
                      row_name=chosen.name)
    except Exception as exc:
        # A RuntimeError here is our own sentence ("Roblox is not installed:
        # ..."), so it is said as it is; anything else keeps its type's name.
        step("Join the game", False,
             str(exc) if type(exc) is RuntimeError else f"{type(exc).__name__}: {exc}",
             "run 'hivemind doctor' and fix what it lists")
        return done()
    try:
        if not step("Join the game", ready.ok, f"{ready.reason} in {ready.seconds:.0f}s",
                    "docs/TROUBLESHOOTING.md lists this message and its fix"):
            return done()
        inp, cap = ready.input, ready.capture
        frame = cap.capture()
        try:
            import cv2
            cv2.imwrite(str(var(*FRAME)), frame[:, :, :3])
        except Exception:
            pass
        h, w = frame.shape[:2]
        step("Game picture size", (w, h) == (1920, 1080), f"{w}x{h}",
             "Hivemind needs 1920x1080")
        # THE TWO READS THAT SAY "THIS CLIENT DRAWS THE GAME WHERE IT WAS
        # MEASURED" (REL-D: every box was cut from the Linux client; a Windows
        # PC's first test says here, in one line each, how far its screen is
        # off). Reads only: nothing is clicked.
        from ..vision import questmenu, screen
        ok, line = screen.report(frame)
        step("Game screen layout", ok, line,
             "the game is drawn differently on this PC than Hivemind was measured on")
        seen = {name: questmenu.button_check(frame, name) for name in questmenu.TEMPLATE_FILES}
        step("Menu buttons in place", all(v[0] for v in seen.values()),
             ", ".join(f"{name} {v[1]:.2f}" for name, v in seen.items()),
             "the row of round buttons at the top left is not where Hivemind looks for it")
        templates = ss.load_templates(ROOT / "data/templates/digits")
        x, y, bw, bh = ss.hud_region(frame, ss.HONEY_REGION)
        honey, _ = digits.read(frame[y:y + bh, x:x + bw], templates)
        step("Read Honey", digits.to_int(honey) is not None, repr(honey),
             "the Honey counter at the top of the game could not be read")
        x, y, bw, bh = ss.hud_region(frame, ss.POLLEN_REGION)
        pollen, _ = digits.read(frame[y:y + bh, x:x + bw], templates)
        step("Read Pollen", digits.parse_fraction(pollen) is not None
             or ss.pollen_bar_fill(frame) is not None, repr(pollen),
             "the Pollen counter at the top of the game could not be read")
        moved = moved or travel
        flow: dict = {}
        for _ in range(KEY_TRIES):
            inp.focus_game()                     # the pointer in the world, as a farm's menus leave it
            flow = {"w": moved(inp, cap, "w")}
            if flow["w"] <= MOVED_PX:            # the honeycomb wall at spawn
                flow["s"] = moved(inp, cap, "s")
            if max(flow.values()) > MOVED_PX:
                break
        step("Keys move the character", max(flow.values()) > MOVED_PX,
             ", ".join(f"{k.upper()} moved the picture {v:.0f} px" for k, v in flow.items()),
             "the game did not react to the keyboard; leave the mouse and keyboard "
             "alone while the test runs")
        inp.release_all()
        left = set(getattr(inp, "held_keys", set()))
        step("All keys released", not left, ", ".join(sorted(left)) or "none held")
    except Exception as exc:
        step("The test itself", False, f"{type(exc).__name__}: {exc}")
    finally:
        try:
            ready.input.release_all()
        except Exception:
            pass
        ready.close()
        tell("The game is closed again.")
    return done()
