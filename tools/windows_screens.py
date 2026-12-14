#!/usr/bin/env python3
"""REL-D in one sitting: is the game drawn on this PC where every box and
template was measured? Read-only. It presses NOTHING in the game: no key, no
click, no focus change. A person walks the character; this only looks.

    windows_screens.py                     live: the game already open, 1920x1080
    windows_screens.py --frames <folder>   offline: frames saved earlier (<key>.png)
    windows_screens.py --dry-run           the repo's own Linux frames (the proof run)
    windows_screens.py --list              print the list of screens and stop

LIVE. For each screen in SCREENS it prints what to show, waits for Enter in
this console, counts down (so the person can click back into the game), takes
ONE frame of the game's window, saves it untouched as PNG, and prints that
screen's checks at once: Enter goes on, r takes it again, s skips it.

WHAT IS CHECKED on every saved frame (the bot's own readers, the calls
tests/unit/test_golden.py's READERS table makes):
  every in-world frame   picture size, check-game's "Game screen layout" and
                         "Menu buttons in place" lines, Honey, Pollen
  per screen             the one reader that screen exists for (SCREENS)
  the three text reads   the Ant Challenge panel (run_farm.is_ant_pass_panel),
                         the refused sprinkler (vision/notices), a dispenser
                         that says it is full after the press (Errand.is_full)
Then tests/vision and tests/unit/test_golden.py run once (the readers on the
kept Linux frames, on THIS PC's OpenCV and tesseract), and one report is
written: <out>/report.md, the frames beside it in <out>/frames.

Every check is PASS, FAIL or INFO (a value written down, nothing to pass);
a screen with no frame is MISSING. Exit 0 when nothing FAILED.

ponytail: "inventory" has no open/shut reader of its own to pass or fail
(act/inventory reads pages through the model), so its frame is kept and only
the common checks run on it.
"""
from __future__ import annotations

import argparse
import difflib
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

FRAME_WH = (1920, 1080)
COUNTDOWN_S = 5
WINDOW_TITLE = "Roblox"
GAME_EXE = "robloxplayerbeta.exe"
PASS, FAIL, INFO, MISSING = "PASS", "FAIL", "INFO", "MISSING"


@dataclass
class Screen:
    key: str
    show: str                    # what the person is asked to put on screen
    checks: tuple = ()           # names in CHECKS, beside the common ones
    world: bool = True           # the HUD is expected on it (common checks run)
    dry: str = ""                # the Linux frame the dry run uses, under tests/fixtures
    optional: bool = False
    # A MENU IS OPEN ON IT, so its own button is drawn pressed and "Menu buttons
    # in place" is written down, not judged. MEASURED 2026-12-14 on
    # golden/quest_menu_open-0929.jpg: quests 0.55 against 0.95 with it shut.
    menu_open: bool = False


SCREENS = (
    Screen("hive_pad", "Stand on your own hive pad (the Make Honey prompt showing).",
           ("pad",), dry="screens/hive_make_honey.png"),
    Screen("field", "Stand in any field, away from every prompt.",
           ("hotbar",), dry="screens/field_earning.png"),
    Screen("quest_menu", "Open the quest menu (the scroll button, top left). Close it after.",
           ("quests_open",), dry="golden/quest_menu_open-0929.jpg", menu_open=True),
    Screen("inventory", "Open the inventory (the backpack button, top left). Close it after.",
           (), dry="", menu_open=True),
    Screen("dispenser", "Stand at any dispenser or the Wealth Clock so its panel shows. "
           "Do not press E.", ("panel",), dry="screens/wealth_clock_cooldown.png"),
    Screen("red_cannon", "Stand at the Red Cannon so 'Fire the Red Cannon' shows. "
           "Do not press E.", ("cannon",), dry="golden/red_cannon-1026.jpg"),
    Screen("ant_panel", "Stand at the Ant Challenge entrance so 'Spend 1 Ant Pass to Play "
           "the Ant Challenge' shows. Do not press E.", ("panel", "ant_panel"), dry=""),
    Screen("sprinkler_refused", "Stand on grass OUTSIDE a field and press your Sprinkler "
           "key once yourself: the red notice at the bottom right.",
           ("notice",), dry="golden/sprinkler_refused-1026.jpg"),
    Screen("dispenser_full", "Optional. A dispenser that says it has nothing for you "
           "AFTER you pressed E yourself (the Free Ant Pass Dispenser with 10 passes: "
           "'You Already Have 10 or More Ant Passes').",
           ("panel", "full"), dry="panels/ant_full.png", optional=True),
)


@dataclass
class Check:
    name: str
    status: str
    detail: str


@dataclass
class Result:
    screen: Screen
    path: Path | None = None
    checks: list = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.path is None:
            return MISSING
        return FAIL if any(c.status == FAIL for c in self.checks) else PASS


# ---- the readers ----------------------------------------------------------
def _templates():
    from hivemind.datapaths import data
    from hivemind.vision import digits
    return digits.TemplateSet.load(data("templates", "digits"))


def _is_crop(frame) -> bool:
    """A panel's own crop (tests/fixtures/panels), not a whole frame."""
    return frame.shape[0] < 400


def panel_words(frame) -> tuple[str, str]:
    """(the top-centre panel's words by tesseract, where they were read)."""
    from hivemind.act import shoplook
    from hivemind.vision import banner
    if _is_crop(frame):
        return shoplook.panel_text(frame), "the crop itself"
    panel = banner.find(frame)
    if panel is None:
        return "", "no panel found (vision/banner.find)"
    return shoplook.panel_text(panel.crop(frame)), f"panel box {panel.box}"


def common(frame, menu_open: bool = False) -> list[Check]:
    from hivemind.brain.farm import HudReader
    from hivemind.vision import questmenu, screen
    out = []
    h, w = frame.shape[:2]
    out.append(Check("Game picture size", PASS if (w, h) == FRAME_WH else FAIL, f"{w}x{h}"))
    ok, line = screen.report(frame)
    out.append(Check("Game screen layout", PASS if ok else FAIL, line))
    seen = {name: questmenu.button_check(frame, name) for name in questmenu.TEMPLATE_FILES}
    out.append(Check("Menu buttons in place",
                     INFO if menu_open else PASS if all(v[0] for v in seen.values()) else FAIL,
                     ", ".join(f"{name} {v[1]:.2f} (best other {v[2]:.2f})"
                               for name, v in seen.items())))
    reader = HudReader(lambda: frame, _templates())
    honey = reader.honey()
    out.append(Check("Read Honey", PASS if honey.state.name == "OK" else FAIL,
                     f"{honey.state.name} {honey.value}"))
    pollen = reader.pollen()
    out.append(Check("Read Pollen", PASS if pollen.state.name == "OK" else FAIL,
                     f"{pollen.state.name} {pollen.value} / {pollen.capacity}"))
    return out


def check_pad(frame) -> list[Check]:
    from hivemind.act import shoplook
    from hivemind.act.hive import _state_of
    from hivemind.vision import screenstate as ss
    there = bool(ss.make_honey_present(frame))
    words = shoplook.prompt_text(frame)
    return [Check("Make Honey prompt (template)", PASS if there else FAIL, str(there)),
            Check("Pad prompt words (tesseract)", INFO,
                  f"{words!r} -> {_state_of(words).name}")]


def check_hotbar(frame) -> list[Check]:
    from hivemind.vision import hotbar_items
    items = tuple(s.item for s in hotbar_items.read(frame))
    return [Check("Hotbar slots", PASS if any(items) else FAIL, repr(items))]


def check_quests_open(frame) -> list[Check]:
    from hivemind.vision import questlist
    side = questlist.side_panel(frame)
    thumb = questlist.thumb(frame)
    return [Check("Quest panel open", PASS if side == "quests" else FAIL, repr(side)),
            Check("Scroll thumb", INFO,
                  "none" if thumb is None else f"{thumb.top}-{thumb.bottom}")]


def check_panel(frame) -> list[Check]:
    words, where = panel_words(frame)
    return [Check("Panel words (tesseract)", PASS if words else FAIL, f"{words!r}; {where}")]


def check_cannon(frame) -> list[Check]:
    from hivemind.act import routes, shoplook
    from hivemind.vision import screenstate as ss
    score = ss.red_cannon_prompt_score(frame) or 0.0
    words = shoplook.prompt_text(frame)
    return [Check("Red Cannon banner (template)",
                  PASS if score >= routes.CANNON_TEMPLATE_CONFIRMS else FAIL,
                  f"{score:.3f}, confirms at {routes.CANNON_TEMPLATE_CONFIRMS}"),
            # the approach confirms on the template; the words are written down
            Check("Red Cannon words (tesseract)", INFO, repr(words))]


def check_ant_panel(frame) -> list[Check]:
    import run_farm
    words, _ = panel_words(frame)
    said = " ".join(words.lower().split())
    ratio = difflib.SequenceMatcher(None, said, run_farm.ANT_CHALLENGE_PHRASE).ratio()
    return [Check("TEXT READ 1, Ant Challenge panel (run_farm.is_ant_pass_panel)",
                  PASS if run_farm.is_ant_pass_panel(words) else FAIL,
                  f"{words!r}; whole-phrase ratio {ratio:.2f}")]


def check_notice(frame) -> list[Check]:
    from hivemind.vision import notices
    box = notices.newest_box(frame)
    words = notices.read_newest(frame)
    kind = notices.kind_of(words)
    return [Check("Red notice found", PASS if box is not None else FAIL,
                  "none" if box is None else str(tuple(int(v) for v in box))),
            Check("TEXT READ 2, refused sprinkler (vision/notices)",
                  PASS if kind == "not_in_field" else FAIL, f"{words!r} -> {kind}")]


def check_full(frame) -> list[Check]:
    from hivemind.act import errands
    words, _ = panel_words(frame)
    table = errands.load(ROOT / "data" / "knowledge" / "errands.yaml")
    hit = sorted(name for name, e in table.items() if e.is_full(words))
    return [Check("TEXT READ 3, dispenser full after the press (Errand.is_full)",
                  PASS if hit else FAIL, f"{words!r} -> {', '.join(hit) or 'no errand calls this full'}")]


CHECKS = {"pad": check_pad, "hotbar": check_hotbar, "quests_open": check_quests_open,
          "panel": check_panel, "cannon": check_cannon, "ant_panel": check_ant_panel,
          "notice": check_notice, "full": check_full}


def examine(screen: Screen, path: Path) -> Result:
    """Every check for one saved frame. A reader that raises is a FAIL with
    its error, never a crash: the sitting goes on."""
    import cv2
    result = Result(screen, path)
    frame = cv2.imread(str(path))
    if frame is None:
        result.checks.append(Check("Frame file", FAIL, f"{path} could not be read"))
        return result
    steps = []
    if screen.world and not _is_crop(frame):
        steps.append(("common", lambda f: common(f, screen.menu_open)))
    steps += [(name, CHECKS[name]) for name in screen.checks]
    for name, fn in steps:
        try:
            result.checks += fn(frame)
        except Exception as exc:
            result.checks.append(Check(name, FAIL, f"{type(exc).__name__}: {exc}"))
    return result


# ---- the live sitting ------------------------------------------------------
def game_window() -> int | None:
    """The visible top-level window of a running Roblox player, by process
    name and title. Looked up only: nothing is focused, moved or resized."""
    import psutil
    from hivemind.platform.win import _user32 as w
    u = w.dll("user32")
    pids = {p.pid for p in psutil.process_iter(["name"])
            if (p.info["name"] or "").lower() == GAME_EXE}
    best = None
    for hwnd in w.top_windows(u):
        if w.window_pid(u, hwnd) not in pids or not u.IsWindowVisible(hwnd):
            continue
        if w.window_title(u, hwnd) == WINDOW_TITLE:
            return hwnd
        best = best or hwnd
    return best


def open_capture():
    from hivemind.platform.win.capture import WinCapture
    if game_window() is None:
        raise SystemExit("Roblox is not open: join Bee Swarm Simulator yourself, "
                         "full screen at 1920x1080, then run this again.")
    return WinCapture(window=game_window)


def graphics_quality() -> str:
    """Roblox's saved Graphics Quality as the doctor reads it ("" unknown)."""
    try:
        from hivemind.platform import gameprefs
        path = gameprefs.settings_file()
        return "" if path is None else str(gameprefs.read(path).get("SavedQualityLevel", ""))
    except Exception:
        return ""


def first_lines(frame, quality: str) -> tuple[bool, list[str]]:
    """(may the sitting start?, what to tell the person BEFORE they walk
    anywhere): the Graphics Quality and the picture's size. Every box was
    measured at Graphics Quality 10; the person changes it, never this tool."""
    h, w = frame.shape[:2]
    lines = [f"Graphics Quality: {quality or 'could not be read'}"
             + ("" if quality == "10" else
                " -- every screen read was measured at 10. Set it to 10 yourself in "
                "Roblox's Settings (Esc > Settings > Graphics Quality) before going on."),
             f"Game picture: {w}x{h}"]
    if (w, h) != FRAME_WH:
        lines.append(f"STOP: the game picture is {w}x{h}, not 1920x1080. Make Roblox full "
                     "screen on a 1920x1080 display at 100% scaling, then run this again. "
                     "Nothing was saved.")
        return False, lines
    return True, lines


def sit(frames_dir: Path, capture, *, ask=input, say=print, sleep=time.sleep,
        countdown: int = COUNTDOWN_S, screens=SCREENS) -> list[Result]:
    """Walk the list with the person. `capture()` returns one frame."""
    import cv2
    frames_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for n, screen in enumerate(screens, 1):
        say(f"\n[{n}/{len(screens)}] {screen.key}: {screen.show}")
        result = Result(screen)
        while True:
            answer = ask("  Enter when ready (s = skip): ").strip().lower()
            if answer == "s":
                break
            for left in range(countdown, 0, -1):
                say(f"  looking in {left}...")
                sleep(1.0)
            frame = capture()
            path = frames_dir / f"{screen.key}.png"
            cv2.imwrite(str(path), frame[:, :, :3])
            result = examine(screen, path)
            for c in result.checks:
                say(f"  {c.status:5} {c.name}: {c.detail}")
            if ask("  Enter = next screen, r = take it again: ").strip().lower() != "r":
                break
        results.append(result)
    return results


def from_folder(folder: Path, screens=SCREENS) -> list[Result]:
    out = []
    for screen in screens:
        path = next((folder / f"{screen.key}{ext}" for ext in (".png", ".jpg")
                     if (folder / f"{screen.key}{ext}").exists()), None)
        out.append(examine(screen, path) if path else Result(screen))
    return out


def dry_run(screens=SCREENS) -> list[Result]:
    fixtures = ROOT / "tests" / "fixtures"
    return [examine(s, fixtures / s.dry) if s.dry and (fixtures / s.dry).exists()
            else Result(s) for s in screens]


# ---- the vision tests and the report ---------------------------------------
def vision_tests(run=subprocess.run) -> tuple[bool, str]:
    """tests/vision and the golden-frame suite on this PC: (green?, pytest's
    last line)."""
    out = run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "tests/vision", "tests/unit/test_golden.py"],
              cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [line for line in (out.stdout or "").splitlines() if line.strip()]
    failed = [line for line in lines if line.startswith(("FAILED", "ERROR"))]
    return out.returncode == 0, "\n".join(failed + lines[-1:])


def report(results: list[Result], tests: tuple[bool, str] | None, *, mode: str,
           seconds: float, when: str) -> str:
    counts = {s: sum(r.status == s for r in results) for s in (PASS, FAIL, MISSING)}
    lines = [f"# Windows screens report ({mode})", "",
             f"{when}; {seconds:.0f} s of checking. Screens: {counts[PASS]} pass, "
             f"{counts[FAIL]} fail, {counts[MISSING]} missing.", ""]
    fails = [(r.screen.key, c) for r in results for c in r.checks if c.status == FAIL]
    lines += ["## Every check that failed", ""]
    lines += [f"- {key} / {c.name}: {c.detail}" for key, c in fails] or ["None."]
    missing = [r.screen.key + (" (optional)" if r.screen.optional else "")
               for r in results if r.status == MISSING]
    lines += ["", "## Screens with no frame", "", ", ".join(missing) or "None."]
    if tests is not None:
        lines += ["", "## tests/vision and tests/unit/test_golden.py on this PC", "",
                  "GREEN" if tests[0] else "NOT GREEN", "", "```", tests[1], "```"]
    lines += ["", "## Screen by screen"]
    for r in results:
        lines += ["", f"### {r.screen.key}: {r.status}", "",
                  f"Asked for: {r.screen.show}", "",
                  f"Frame: {r.path.name if r.path else 'none'}", ""]
        lines += [f"- {c.status} {c.name}: {c.detail}" for c in r.checks]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--frames", type=Path, help="check frames saved earlier (<key>.png)")
    ap.add_argument("--dry-run", action="store_true", help="the repo's Linux frames")
    ap.add_argument("--list", action="store_true", help="print the screens and stop")
    ap.add_argument("--out", type=Path, help="the report's folder")
    ap.add_argument("--countdown", type=int, default=COUNTDOWN_S)
    ap.add_argument("--no-tests", action="store_true", help="skip the pytest step")
    args = ap.parse_args(argv)
    if args.list:
        for n, s in enumerate(SCREENS, 1):
            print(f"{n}. {s.key}: {s.show}")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if args.out is None:
        from hivemind.datapaths import var
        args.out = var("reports", f"windows-screens-{stamp}")
    args.out.mkdir(parents=True, exist_ok=True)
    began = time.monotonic()
    if args.dry_run:
        mode, results = "dry run on tests/fixtures", dry_run()
    elif args.frames:
        mode, results = f"saved frames in {args.frames.name}", from_folder(args.frames)
    else:
        cap = open_capture()
        try:
            mode = "live"
            go, lines = first_lines(cap.capture(), graphics_quality())
            print("\n".join(lines))
            if not go:
                return 2
            results = sit(args.out / "frames", cap.capture, countdown=args.countdown)
        finally:
            cap.close()
        began = time.monotonic()            # the person's walking is not our run time
    tests = None if args.no_tests else vision_tests()
    text = report(results, tests, mode=mode, seconds=time.monotonic() - began,
                  when=time.strftime("%Y-%m-%d %H:%M"))
    (args.out / "report.md").write_text(text, encoding="utf-8")
    print(f"\nreport: {args.out / 'report.md'}")
    for r in results:
        print(f"  {r.status:7} {r.screen.key}")
    return 1 if any(r.status == FAIL for r in results) or (tests and not tests[0]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
