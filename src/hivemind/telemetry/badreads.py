"""THE FRAME OF A COUNTER READ THAT FAILED, kept once per kind per run.

MEASURED on the Windows run of 14 Dec 2026 (run 3): the run's last line said
"6 unreadable counter reads — 4 reads with no HUD" and nothing else did. No
text, no frame: the ten reads could not be looked at afterwards, and the one
such fault that WAS found that day (the slash height, vision/screenstate
SLASH_TALLER) was found only because a 60 s HUD wait happened to keep frames.

So the first failed read of each kind in a run keeps the whole frame and the
text that was read, under var/badreads/<run stamp>/:

    pollen-unreadable.jpg + .txt    the Pollen counter did not parse
    honey-unreadable.jpg  + .txt    the Honey counter did not parse
    no-hud.jpg            + .txt    the pills were not found at all

ONE PER KIND, NOT EVERY READ: a gather reads the counter several times a
second, and a counter that fails once usually fails for the same reason each
time. Three frames a run answers "what did it look like"; three hundred
would fill the disk to say the same thing.

Look-only: nothing here changes a read, a verdict or a key press, and it
never raises -- a full disk or a frame that will not encode keeps nothing.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

KINDS = ("pollen-unreadable", "honey-unreadable", "no-hud")
# Run folders kept; the oldest go first. ~0.3 MB a frame, three a run.
KEEP_RUNS = 40
JPEG_QUALITY = 90


def _encode(frame: Any) -> bytes | None:
    import cv2
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    return buf.tobytes() if ok else None


class BadReadKeeper:
    """`keep(kind, frame, text, score)` writes the first of each kind."""

    def __init__(self, directory: str | Path, stamp: str | None = None,
                 say: Callable[[str], None] | None = None,
                 encode: Callable[[Any], bytes | None] = _encode,
                 allowed: Callable[[Path], bool] | None = None):
        self.directory = Path(directory)
        self.stamp = stamp or time.strftime("%Y%m%d-%H%M%S")
        self.say = say
        self.encode = encode
        self.allowed = allowed
        self.kept: dict[str, Path] = {}
        self._pruned = False

    def keep(self, kind: str, frame: Any, text: str = "",
             score: float | None = None, note: str = "") -> Path | None:
        """The path written, or None (already kept this run, no frame, the
        disk is low, or the write failed). Never raises."""
        if kind in self.kept or frame is None:
            return None
        try:
            if not self._room():
                return None
            data = self.encode(frame)
            if not data:
                return None
            out = self.directory / self.stamp
            out.mkdir(parents=True, exist_ok=True)
            path = out / f"{kind}.jpg"
            path.write_bytes(data)
            (out / f"{kind}.txt").write_text(self._words(kind, text, score, note),
                                             encoding="utf-8")
            # Marked only once the file exists: a failed write tries the
            # next failed read instead of giving up on the kind for the run.
            self.kept[kind] = path
            self._prune()
        except Exception:
            return None
        if self.say is not None:
            try:
                self.say(f"kept the frame of this run's first {kind.replace('-', ' ')} "
                         f"read{self._read_as(text, score)} ({path})")
            except Exception:
                pass
        return path

    # ---- internals --------------------------------------------------------
    def _room(self) -> bool:
        if self.allowed is not None:
            return bool(self.allowed(self.directory))
        from . import storage
        return storage.frames_allowed(self.directory)

    @staticmethod
    def _read_as(text: str, score: float | None) -> str:
        if not text and score is None:
            return ""
        at = "" if score is None else f" at confidence {score:.2f}"
        return f": read {text!r}{at}"

    def _words(self, kind: str, text: str, score: float | None, note: str) -> str:
        lines = [f"kind: {kind}",
                 f"at: {time.strftime('%Y-%m-%d %H:%M:%S')}",
                 f"text read: {text!r}",
                 f"confidence: {'' if score is None else format(score, '.2f')}"]
        if note:
            lines.append(f"note: {note}")
        lines.append("One frame per kind per run (telemetry/badreads); later "
                     "reads of this kind in the run were counted, not kept.")
        return "\n".join(lines) + "\n"

    def _prune(self) -> None:
        if self._pruned:
            return
        self._pruned = True
        try:
            runs = sorted(p for p in self.directory.iterdir() if p.is_dir())
        except OSError:
            return
        for old in runs[:-KEEP_RUNS] if len(runs) > KEEP_RUNS else []:
            try:
                for f in old.iterdir():
                    f.unlink()
                old.rmdir()
            except OSError:
                pass
