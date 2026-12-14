"""Where the data files live, resolved from the package rather than the cwd.

Six modules used to spell their defaults as `Path("data/world/...")`, which is
relative to whatever directory the process happened to start in. That is not a
theoretical problem:

  * running the identical test suite from /tmp gave 9 failures and 19 skips
    instead of 414 passes
  * `hivemind.gui --demo` launched from the home directory showed an EMPTY
    Fields tab, because load_layout swallows the OSError and every subsequent
    FieldStatus event is dropped for an unknown field -- a silent wrong answer,
    which is the worst kind
  * the .desktop entry happens to set Path=, but its [Desktop Action Demo]
    entry does not, and any shell launch from elsewhere hits it

The project is ~80% data by design, so "find the data" is load-bearing enough
to have one answer in one place.

An environment override exists for the case where the data directory is
genuinely somewhere else (a packaged install, a test fixture tree). It is read
once at import; nothing here caches a stat, so a missing file still surfaces as
a normal OSError at the point of use.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

# src/hivemind/datapaths.py -> parents[2] is the project root that holds data/
_PACKAGE_ROOT = Path(__file__).resolve().parents[2]

DATA_ROOT = Path(os.environ.get("HIVEMIND_DATA", _PACKAGE_ROOT / "data"))

# Runtime state the bot ACCUMULATES, as opposed to data it ships with: the
# harvest log the degradation regression reads, and anything else that grows
# while it plays. Separate from DATA_ROOT because one is read-only content and
# the other is written during a session.
VAR_ROOT = Path(os.environ.get("HIVEMIND_VAR", _PACKAGE_ROOT / "var"))


def data(*parts: str) -> Path:
    """Resolve a path under the data root: data('world', 'fields.yaml')."""
    return DATA_ROOT.joinpath(*parts)


def var(*parts: str) -> Path:
    """Resolve a path under the runtime-state root: var('harvests.jsonl')."""
    return VAR_ROOT.joinpath(*parts)


# WHERE THE REST LIVES (RL6 phase 2, the `Paths` seam of platform/api).
# Here and not in platform/, because world/ and telemetry/ may not import
# platform (tests/unit/test_layering.py) and both need these. On Linux each is
# exactly the path that was spelt out at its call sites before; platformdirs
# is imported only on Windows, so the system python (telegram_alerts) needs
# nothing new.
WINDOWS = os.name == "nt"


def config_dir() -> Path:
    """settings.yaml, server.yaml, telegram.env: ~/.config/hivemind
    (HIVEMIND_CONFIG overrides it: a demo's own folder, use_demo_dirs)."""
    if os.environ.get("HIVEMIND_CONFIG"):
        return Path(os.environ["HIVEMIND_CONFIG"])
    if WINDOWS:
        import platformdirs
        return Path(platformdirs.user_config_dir("Hivemind", appauthor=False))
    return Path.home() / ".config/hivemind"


def runtime_dir() -> Path:
    """Short-lived files (the live-view JPEG, the IPC socket): $XDG_RUNTIME_DIR."""
    if WINDOWS:
        import platformdirs
        return Path(platformdirs.user_runtime_dir("Hivemind", appauthor=False))
    return Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))


def local_appdata(environ=os.environ) -> Path:
    """%LOCALAPPDATA% on Windows, without ever needing a home folder: the old
    `environ.get("LOCALAPPDATA", Path.home())` worked Path.home() out on every
    call, and that raises with no USERPROFILE (a child started with a bare
    env); through session_logs_dir, at import, it stopped the bot importing.
    expanduser never raises."""
    local = environ.get("LOCALAPPDATA")
    return Path(local) if local else Path(os.path.expanduser("~")) / "AppData" / "Local"


def pass_utf8_mode_on(environ=os.environ, utf8_mode=None) -> bool:
    """A CHILD DOES NOT INHERIT `-X utf8`. The installed window starts with it
    (installer/hivemind.iss), so it reads and prints UTF-8, but a Python it
    starts without UTF8_ENV is back on cp1252. MEASURED 2026-12-10, Windows 11:
    under `python -X utf8`, telegram_alerts.settings_text's child printed a
    middle dot as byte 0xb7, the parent could not decode it and the reply was
    lost. Naming the mode in the environment makes every child inherit it.
    Called once from hivemind/__init__ on Windows. True when it set it."""
    import sys
    on = sys.flags.utf8_mode if utf8_mode is None else utf8_mode
    if not on or environ.get("PYTHONUTF8"):
        return False
    environ["PYTHONUTF8"] = "1"
    return True


def session_logs_dir() -> Path:
    """Where the client keeps one log per session (platform/lastserver).
    Windows: %LOCALAPPDATA%/Roblox/logs, MEASURED 2026-10-26 on Windows 11
    (docs/pending/windows-platform-check.md): it exists and holds one Player
    log per session, beside crash-handler and installer logs (NOT_SESSION_LOGS)."""
    if WINDOWS:
        return local_appdata() / "Roblox" / "logs"     # asked for AT IMPORT (platform/lastserver)
    return Path.home() / ".var/app/org.vinegarhq.Sober/data/sober/sober_logs"


# NOT A GAME SESSION'S LOG. MEASURED 2026-10-26 on Windows 11 (the client's
# logs folder, docs/pending/windows-platform-check.md): beside each
# "<version>_<stamp>_Player_<hex>_last.log" the client writes a
# "<version>_<stamp>_Player_<hex>_CrashHandler_last.log" (29 crash-handler
# logs for 31 Player logs), modified 2-3 s AFTER its Player log when a
# session ends, and an update writes "..._RobloxPlayerInstaller_<hex>.log".
# Neither holds a join or a heartbeat. The Player glob below matched the
# crash handler's too, so "the newest" could be one of those: ClientLog
# tailed a file with no heartbeat, and platform/lastserver (every *.log)
# found no server after any session.
NOT_SESSION_LOGS = ("CrashHandler", "Installer")


def is_session_log(name: str) -> bool:
    """A client log of a game session, not a crash handler's or an installer's."""
    return not any(part in name for part in NOT_SESSION_LOGS)


def client_log() -> Path | None:
    """The client log to tail now. Linux: var/sober.log, Sober's stdout as
    act/bootstrap keeps it. Windows: the newest Player log, None before any."""
    if WINDOWS:
        return newest_session_log(session_logs_dir(), "*_Player_*_last.log")
    return var("sober.log")


def client_logs() -> list[Path]:
    """Every log the client log may be re-picked from while a run goes on
    (platform/clientlog.ClientLog `candidates`). Windows: the Player logs that
    `is_session_log`; Linux: [] (its one log is var/sober.log). Never raises."""
    if not WINDOWS:
        return []
    try:
        return [p for p in session_logs_dir().glob("*_Player_*_last.log")
                if is_session_log(p.name) and p.is_file() and not p.is_symlink()]
    except OSError:
        return []


def newest_session_log(folder: Path, pattern: str = "*.log") -> Path | None:
    """The newest file in `folder` matching `pattern` that `is_session_log`;
    None when there is none or the folder cannot be read."""
    try:
        logs = [(p.stat().st_mtime, p) for p in Path(folder).glob(pattern)
                if is_session_log(p.name) and p.is_file() and not p.is_symlink()]
    except OSError:
        return None
    return max(logs, key=lambda pair: pair[0])[1] if logs else None


def use_bundled_tesseract(root: Path = _PACKAGE_ROOT, environ=os.environ) -> bool:
    """THE INSTALLED APP'S TESSERACT (RL6i). The Windows installer puts the UB
    Mannheim build in <install>/tesseract, which is not on PATH. Prepending it
    here lets every caller that runs a bare `tesseract` (14 modules) find it
    unchanged, in this process and in every child it starts (the watchdog, the
    farm), and points TESSDATA_PREFIX at its own afr data. Called once from
    hivemind/__init__ on Windows; does nothing without the bundled copy (the
    dev .bat kit, Linux). True when it is in use."""
    folder = Path(root) / "tesseract"
    if not (folder / "tesseract.exe").is_file():
        return False
    path = environ.get("PATH", "")
    if not path.startswith(str(folder) + os.pathsep):   # a child inherits it already
        environ["PATH"] = str(folder) + os.pathsep + path
    # MEASURED 2026-12-14 on Windows 11, the app copied under a user folder
    # named 'Zoë Müller-Łukasz 東京': tesseract.exe reads this variable in the
    # ANSI code page, saw 'Müller-Lukasz ??', found no afr, and every text
    # read came back '' with no error. With the folder's 8.3 short name
    # ('ZOMLLE~1') the same read returned its line. Letters the code page has
    # (ë and ü alone) were never the problem for Tesseract.
    environ["TESSDATA_PREFIX"] = ascii_path(folder / "tessdata")
    return True


def ascii_path(path, short=None) -> str:
    """`path` as a program that only takes ANSI paths can open it: unchanged
    when it is plain ASCII or this is not Windows, else Windows' 8.3 short
    form when the drive keeps one (the long path again when it does not)."""
    text = str(path)
    if text.isascii() or not (WINDOWS or short):
        return text
    if short is None:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        got = ctypes.windll.kernel32.GetShortPathNameW(text, buf, 1024)
        return buf.value if 0 < got < 1024 and buf.value.isascii() else text
    return short(text)


def print_any_letter(streams=None) -> int:
    """A letter the console's code page lacks is printed as its \\uXXXX escape
    instead of ending the program. MEASURED 2026-12-14: the selftest's first
    line prints sys.executable, and under 'Zoë Müller-Łukasz 東京' with its
    output piped (cp1252) that was a UnicodeEncodeError before any check ran.
    UTF-8 streams are left alone. Returns how many streams it changed."""
    import sys
    changed = 0
    for stream in (sys.stdout, sys.stderr) if streams is None else streams:
        encoding = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
        if stream is None or encoding.startswith("utf") or not hasattr(stream, "reconfigure"):
            continue
        stream.reconfigure(errors="backslashreplace")
        changed += 1
    return changed


def imread_any(path, flags=None, _plain=None):
    """cv2.imread for a path with letters outside ASCII. MEASURED 2026-12-14:
    OpenCV 5.0.0 on Windows opens files by the ANSI name, so under a user
    folder 'Zoë Müller' cv2.imread returned None for every shipped template
    (digits.TemplateSet.load: 0 of 12, Honey and Pollen unreadable) and
    cv2.imwrite returned False and saved nothing, both without an error.
    Python opens the same file; OpenCV decodes the bytes."""
    import cv2
    import numpy as np
    flags = cv2.IMREAD_COLOR if flags is None else flags
    if str(path).isascii() and _plain is not None:
        return _plain(path, flags)
    try:
        raw = np.fromfile(str(path), np.uint8)
    except OSError:
        return None
    return cv2.imdecode(raw, flags) if raw.size else None


def imwrite_any(path, image, params=None, _plain=None) -> bool:
    """cv2.imwrite's other half: see imread_any."""
    import cv2
    if str(path).isascii() and _plain is not None:
        return _plain(path, image, params or [])
    try:
        ok, raw = cv2.imencode(Path(str(path)).suffix or ".png", image, params or [])
        if ok:
            raw.tofile(str(path))
        return bool(ok)
    except (OSError, cv2.error):
        return False


def open_images_by_any_name() -> bool:
    """Make every cv2.imread / cv2.imwrite in this process (47 call sites in
    28 modules) take a non-ASCII path, by routing those through imread_any /
    imwrite_any; an ASCII path still goes to OpenCV's own function, untouched.
    Called once from hivemind/__init__ on Windows. True when it is in place."""
    try:
        import cv2
    except ImportError:
        return False
    if getattr(cv2.imread, "any_name", False):
        return True
    plain_read, plain_write = cv2.imread, cv2.imwrite

    def imread(filename, flags=cv2.IMREAD_COLOR):
        return imread_any(filename, flags, _plain=plain_read)

    def imwrite(filename, img, params=None):
        return imwrite_any(filename, img, params, _plain=plain_write)

    imread.any_name = imwrite.any_name = True
    cv2.imread, cv2.imwrite = imread, imwrite
    return True


def use_demo_dirs(environ=os.environ) -> Path:
    """A DEMO KEEPS AWAY FROM THE REAL APP'S FILES (the Windows review's check
    of the UI preview, 2026-10-22: it showed the real server name and
    share link from settings, and its switches would change the real bot).
    Settings and var/ go to a separate demo folder, so a replay never reads
    or writes the user's settings.yaml, secrets.env, telegram.env or var/.
    Called by gui/__main__ for --demo / --replay, before settings load."""
    global VAR_ROOT
    if WINDOWS:
        import platformdirs
        root = Path(platformdirs.user_data_dir("Hivemind Demo", appauthor=False))
    else:
        root = Path.home() / ".local/share/hivemind-demo"
    # THE DEMO STARTS FROM THE SAFE PRESET, as a real first run does (the
    # installer's settings.yaml). On the schema defaults it showed switches a
    # new player never sees (FOUND 2026-10-26, the usability review). Never
    # over a demo's own changes; without the preset it runs on the defaults.
    settings = root / "config" / "settings.yaml"
    try:
        if not settings.is_file() or not settings.stat().st_size:
            settings.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(data("presets", "safe-first-run.yaml"), settings)
    except OSError:
        pass
    environ["HIVEMIND_DEMO"] = "1"                # read by pages that say "Press Start"
    environ["HIVEMIND_CONFIG"] = str(root / "config")
    environ["HIVEMIND_VAR"] = str(root / "var")
    VAR_ROOT = root / "var"
    return root
