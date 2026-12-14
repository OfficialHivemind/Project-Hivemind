"""The local vision model: asking a question about what is on screen.

WHAT IT IS FOR, AND WHAT IT IS NOT FOR

Classical CV does the work that happens every frame: HUD digits in 0.3 ms,
tokens by HSV, screens by structure. A 7B model cannot run at 30 fps and does
not need to. This is for the handful of questions that are *rare, awkward and
open-ended*, where a template would have to be written in advance for something
nobody has seen yet:

    an unknown dialog        "what does this box say, and what are its buttons?"
    a quest board            "list the objectives and their progress"
    being stuck              "what is in front of the character?"
    a new field              "is this open ground or a wall?"

All four share a shape: they happen occasionally, a wrong answer is recoverable,
and writing a template first is impossible because the whole point is that the
screen is unfamiliar.

IT NEVER INVENTS AN ANSWER

`ask()` returns None when the model is unavailable, times out, or replies with
something unusable. It does not fall back to a guess, and callers must handle
None -- because the alternative is a plausible sentence about a screen nobody
looked at, which is worse than no answer at all. `available()` and `reason`
say what is wrong in words a user can act on.

IT GETS CHEAPER AND MORE DETERMINISTIC WITH USE

Every answer is cached against a hash of the exact image region plus the exact
question. Bee Swarm's dialogs are static images, so the second time the bot
meets one the answer is a dictionary lookup: free, instant, and identical. A
model that is nondeterministic on first sight becomes a lookup table over time,
which is the property that makes it safe to depend on at all.

WHY OLLAMA OVER A PYTHON RUNTIME

It is packaged by the major distros, it keeps the model resident
between calls, and it runs as a separate process -- so a model that wedges or
runs out of VRAM cannot take the bot down with it. The Vulkan build works
across GPU vendors without extra drivers.
Talking to it is plain HTTP, so nothing here needs a heavyweight dependency.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from ..datapaths import var
from ..platform.current import memory
from ..world import aimode

DEFAULT_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen2.5vl:7b"
CACHE_DIR = var("vlm_cache")
# EVERY REAL ANSWER KEPT WITH ITS PICTURE AND QUESTION, for training a small
# model from the big one later (research 2026-10-21: 143,964 cached answers,
# none usable, the cache keeps the text under a hash only). Written only when
# the folder exists, so an install opts in by making it (it may be a link to
# another drive); a call costs seconds, so the rate stays small.
SAMPLES_DIR = var("vlm_samples")
# WHAT THE MODEL IS ASKED FOR AND HOW OFTEN (ROADMAP S12): one line per
# question, the asking function, seconds and cached or not, in the cache
# folder (`use.jsonl`). `usage()` adds it up for the doctor, so the frequent
# askers can move to the cheap readers. NOT MEASURED YET how often each
# caller asks live: that is what this file is for.
USAGE_FILE = "use.jsonl"

# A vision model on a 7B checkpoint answers in single-digit seconds. Past this
# something is wrong -- the model is swapping, or the request is queued behind
# another -- and the bot should get on with its life rather than block.
DEFAULT_TIMEOUT = 45.0
# How long to wait when merely asking whether the server is up.
PROBE_TIMEOUT = 2.0
# After a question that ran out DEFAULT_TIMEOUT, none is asked for this long.
# MEASURED 2026-12-11/12 (run 1302): with another program's model filling the
# server, each read of a machine's panel stood 45 s and gave nothing, three
# reads in a row after a press. The callers have a reader without the model.
# ponytail: one fixed pause; lengthen it on repeats if 2 minutes proves short.
QUIET_AFTER_TIMEOUT_S = 120.0

# How long ollama keeps the weights resident after an answer.
#
# MEASURED THE HARD WAY: the Linux OOM killer terminated the agent twice while
# a live game test was running. On this test machine the peak stack is
# Sober (Roblox) plus a nested compositor plus the desktop app plus a 6 GB
# model -- with most of the swap already consumed. Ollama's own default
# keeps a model resident for five minutes after the last request, which is
# exactly long enough to still be holding it when the game loads.
#
# 30s is long enough that a burst of questions about one screen reuses the
# loaded weights, and short enough that the model is gone before a game test
# starts. `unload()` makes it immediate when we know we are done.
# MEASURED on a test PC, because the
# original 30 s was chosen when the model was believed to cost system memory:
#
#     system RAM   +295 MB
#     VRAM         +6.27 GB
#     ollama ps     qwen2.5vl:7b  100% GPU
#
# The weights live in VRAM. They cost about 300 MB of system RAM, so the model
# was never a candidate for the OOM kills, and dropping it every 30 seconds
# bought almost nothing while paying a ~20 s reload for the next question.
#
# What unloading DOES free is VRAM, which the game also wants -- so
# `unload()` still exists and is still called before a launch. It is just no
# longer something to do between two questions asked a minute apart.
DEFAULT_KEEP_ALIVE = "10m"

# WHO THE MODEL IS, and it is prepended to every question unless a caller
# turns it off. The owner asked for this directly: the AI should know its only
# task is to play Bee Swarm.
#
# MEASURED difference it makes: asked "what do you see" on a real gameplay
# frame with no context, the reply was "a screenshot from a video game...
# possibly a beekeeping simulation" -- accurate, and no use to anything.
TASK = (
    "You are the eyes of an autonomous bot whose only job is to play the "
    "Roblox game Bee Swarm Simulator on its owner's behalf. Every image you "
    "are shown is a screenshot of that game, captured live while the bot is "
    "playing. Your answers are used to decide what the bot does next and to "
    "diagnose it when it goes wrong, so be concrete and specific about what "
    "is actually visible. If you cannot tell, say so plainly rather than "
    "guessing — a wrong answer is worse than no answer here."
)

# MEASURED on this machine, same question and same frame, model already
# resident on the GPU:
#
#     1920x1080   1,838 KB   3.7 s
#     1280x720      922 KB   1.6 s
#     960x540       585 KB   1.6 s
#     640x360       291 KB   1.6 s
#
# Full resolution costs over two seconds and buys nothing -- the 640-wide
# answer was the most detailed of the four ("a hexagonal platform... blue
# flowers with yellow centers"). Anything at or below the cap is left exactly
# as it is, so small crops -- a prompt panel is 352x58 -- keep every pixel,
# which is what reading text off them depends on.
MAX_WIDTH = 1280


def _learned_context() -> str:
    """What this bot has worked out by playing, appended to every question.

    THIS IS WHAT MAKES IT A SPECIALIST RATHER THAN A GENERAL MODEL BEING
    ASKED ABOUT A GAME. The owner: an AI dedicated to Bee Swarm alone, which
    knows everything about it and keeps growing that knowledge.

    qwen2.5vl:7b has vague second-hand knowledge of Bee Swarm -- asked what it
    saw on a real frame with no context it offered "possibly a beekeeping
    simulation". What it does not have is anything about THIS account, THIS
    client or what this bot has already discovered: that a free pad reads
    "Claim Hive", that the shop is not a destination, that dying empties the
    backpack. Those came from playing, and now they travel with every
    question.

    It never raises and never blocks a question: a knowledge base that can
    break vision is worse than one that is briefly out of date.
    """
    try:
        from .knowledge import for_playing
        briefing = for_playing()
    except Exception:
        return ""
    return f"\n\n{briefing}" if briefing else ""


def _shrink(image_png: bytes) -> bytes:
    """Downscale an oversized frame. Returns the original on any failure."""
    try:
        import cv2
        import numpy as np
        buf = np.frombuffer(image_png, dtype=np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if img is None or img.shape[1] <= MAX_WIDTH:
            return image_png
        scale = MAX_WIDTH / float(img.shape[1])
        small = cv2.resize(img, None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_AREA)
        ok, out = cv2.imencode(".png", small)
        return out.tobytes() if ok else image_png
    except Exception:
        return image_png


@dataclass(frozen=True)
class Answer:
    """What the model said, and how much it cost to find out."""
    text: str
    model: str
    seconds: float
    cached: bool

    def describe(self) -> str:
        how = "cached" if self.cached else f"{self.seconds:.1f}s"
        return f"{self.text}  [{self.model}, {how}]"


class VisionModel:
    """A local vision-language model, or an honest report of its absence."""

    def __init__(self, host: str = DEFAULT_HOST, model: str = DEFAULT_MODEL,
                 cache_dir: Path | str = CACHE_DIR,
                 timeout: float = DEFAULT_TIMEOUT, enabled: bool = True,
                 keep_alive: str = DEFAULT_KEEP_ALIVE):
        self.host = host.rstrip("/")
        self.model = model
        self.cache_dir = Path(cache_dir)
        self.timeout = timeout
        self.enabled = enabled
        self.keep_alive = keep_alive
        self.reason = "" if enabled else "turned off in settings"
        self.calls = 0
        self.cache_hits = 0

    # ---- availability -----------------------------------------------------
    def available(self) -> bool:
        """Is the server up with our model loaded? Sets `reason` if not.

        Deliberately cheap and deliberately not cached: the server can be
        started or stopped while the bot runs, and a stale "unavailable" would
        keep a working model switched off for the rest of the session.
        """
        if not self.enabled:
            self.reason = "turned off in settings"
            return False
        try:
            with urllib.request.urlopen(f"{self.host}/api/tags",
                                        timeout=PROBE_TIMEOUT) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            self.reason = (f"no model server at {self.host} ({exc.reason}) — "
                           "sudo pacman -S ollama-vulkan && "
                           "sudo systemctl enable --now ollama")
            return False
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.reason = f"model server gave an unusable reply: {exc}"
            return False

        names = [entry.get("name", "") for entry in body.get("models", [])]
        if not any(name.startswith(self.model.split(":")[0]) for name in names):
            self.reason = (f"{self.model} is not pulled yet — "
                           f"ollama pull {self.model}"
                           + (f"  (installed: {', '.join(names)})" if names else ""))
            return False
        self.reason = ""
        return True

    # ---- asking -----------------------------------------------------------
    def ask(self, image_png: bytes, question: str,
            use_cache: bool = True, context: str | None = TASK,
            essential: bool = False) -> Answer | None:
        """Ask about an image. None means no answer, never a guess.

        `image_png` is encoded bytes rather than an array on purpose: the cache
        key must be the EXACT bytes the model saw, so the same screen gives the
        same key, and callers crop to the region that matters before encoding.

        `context` tells the model what it is looking at and what it is for.
        Without it the answers are generic -- asked "what do you see" on a real
        frame it replied "a screenshot from a video game... possibly a
        beekeeping simulation", which is true and useless. Pass None to ask a
        bare question.
        """
        # NOTHING IS ASKED ONCE A STOP IS REQUESTED (`cancelled`, set by
        # run_farm to its stop flag): one question may take DEFAULT_TIMEOUT
        # (45 s), longer than the window's Stop waits (25 s) before it kills.
        # SEEN 2026-12-10: both stops that day that ran out the grace came
        # seconds after "recycled the vision model's server" and five seconds
        # into a walk, whose end asks the model where it is [the question in
        # flight is ASSUMED; gui/launcher now dumps the stacks to confirm].
        cancelled = getattr(self, "cancelled", None)
        if callable(cancelled) and cancelled():
            return None
        image_png = _shrink(image_png)
        if context:
            question = f"{context}{_learned_context()}\n\n{question}"
        key = self._key(image_png, question)
        if use_cache:
            hit = self._read_cache(key)
            if hit is not None:
                self.cache_hits += 1
                self._log_use(_caller(), 0.0, cached=True)
                return Answer(hit, self.model, 0.0, cached=True)

        if not self.available():
            return None
        if not self.room_to_load(essential=essential):
            return None
        # NOR FOR A WHILE AFTER A QUESTION TIMED OUT (QUIET_AFTER_TIMEOUT_S).
        quiet = getattr(self, "_quiet_until", 0.0) - time.monotonic()
        if quiet > 0:
            self.reason = (f"the model timed out a moment ago — not asked again "
                           f"for {quiet:.0f}s")
            return None

        payload = json.dumps({
            "model": self.model,
            "prompt": question,
            "images": [base64.b64encode(image_png).decode("ascii")],
            "stream": False,
            "keep_alive": self.keep_alive,
            # Deterministic decoding. The whole value of the cache is that the
            # same screen gives the same answer; sampling would undermine it
            # before the cache ever got the chance to.
            "options": {"temperature": 0.0, "seed": 7},
        }).encode("utf-8")

        started = time.monotonic()
        try:
            request = urllib.request.Request(
                f"{self.host}/api/generate", data=payload,
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            self.reason = f"the model did not answer: {exc.reason}"
            self._note_timeout(started)
            return None
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.reason = f"unusable reply from the model: {exc}"
            self._note_timeout(started)
            return None

        text = str(body.get("response", "")).strip()
        if not text:
            self.reason = "the model returned an empty answer"
            return None

        self.calls += 1
        elapsed = time.monotonic() - started
        if use_cache:
            self._write_cache(key, text)
        self._keep_sample(key, image_png, question, text)
        self._log_use(_caller(), elapsed, cached=False)
        return Answer(text, self.model, elapsed, cached=False)

    def _log_use(self, caller: str, seconds: float, cached: bool) -> None:
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            with open(self.cache_dir / USAGE_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps({"at": round(time.time()), "by": caller,
                                    "s": round(seconds, 2), "cached": cached}) + "\n")
        except OSError:
            pass            # a usage line that cannot be written is not an error

    def _note_timeout(self, started: float) -> None:
        """A question that failed after most of `timeout` was a timeout: the
        next ones are not asked for QUIET_AFTER_TIMEOUT_S."""
        if time.monotonic() - started >= 0.8 * self.timeout:
            self._quiet_until = time.monotonic() + QUIET_AFTER_TIMEOUT_S

    def unload(self) -> bool:
        """Ask ollama to drop the weights NOW, and say whether it worked.

        Called before anything heavy starts -- a game launch, a long capture
        run. Six gigabytes is the difference between a test that finishes and
        one the OOM killer ends, and this machine has already lost two agents
        that way.

        A zero `keep_alive` on an empty prompt is ollama's documented way to
        evict a model without generating anything.

        NOT WHEN THIS BOT HAS IT TURNED OFF (`perf.vlm`): the server is the
        machine's, and the alt's bot (tools/alt), which runs without it, would
        otherwise drop the main's weights at every start and memory check --
        a ~20 s reload in the middle of the main's play.
        """
        if not self.enabled:
            return False
        # NOR WHEN OURS IS NOT THE ONE LOADED: the request names our model, and
        # a server holding only somebody else's has nothing of ours to drop.
        if self.loaded_models() and self.resident_bytes() == 0:
            return False
        payload = json.dumps({"model": self.model, "prompt": "",
                              "keep_alive": 0}).encode("utf-8")
        try:
            request = urllib.request.Request(
                f"{self.host}/api/generate", data=payload,
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=PROBE_TIMEOUT * 5):
                return True
        except (urllib.error.URLError, OSError, ValueError):
            return False        # nothing loaded, or no server: either is fine

    def room_to_load(self, essential: bool = False) -> bool:
        """Would asking now load the weights into a machine without room?

        A question to a dropped model reloads it. The reload costs about
        platform/memory.MODEL_LOAD_COST_GB of system memory, and every image
        asked after it adds about a tenth of a gigabyte until the model is
        dropped again (MEASURED, see platform/memory). Before this, run_farm
        dropped the model below its floor and the very next feed read loaded
        it straight back -- run-452.log shows the drop every three minutes.
        An answer that has to wait for room is a missed feed line; memory
        taken from the owner's game is a crash.

        Only a LOCAL server is checked: this machine's memory says nothing
        about another's. Loaded already: nothing to add, so always yes.
        """
        if not self.host.startswith(("http://127.0.0.1", "http://localhost")):
            return True
        need = memory.ESSENTIAL_LOAD_GB if essential else memory.MODEL_LOAD_GB
        now = memory.read()
        if now.total_gb == 0.0 or now.available_gb >= need:
            return True
        if self.resident_bytes() > 0:
            return True
        self.reason = (f"not loading the vision model: {now.available_gb:.1f} "
                       f"GB free and loading it needs {need:.1f} GB — another "
                       f"program is using the memory; it loads once there is "
                       f"room")
        return False

    def loaded_models(self) -> list:
        """What the server has loaded (ollama's /api/ps), [] when nothing is
        or it cannot be asked."""
        try:
            with urllib.request.urlopen(f"{self.host}/api/ps",
                                        timeout=PROBE_TIMEOUT) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError,
                json.JSONDecodeError):
            return []
        return [m for m in body.get("models", []) if isinstance(m, dict)]

    def resident_bytes(self) -> int:
        """How much of OUR model the server has loaded. 0 when none of it is.

        ONLY OURS. MEASURED 2026-12-11: the machine's server held another
        program's 12 GB model and none of ours, and this said "loaded
        already" -- so a load went ahead into a machine without room, and
        run_farm took that model's size for our own prompt cache.
        """
        ours = {self.model, f"{self.model}:latest", self.model.removesuffix(":latest")}
        return sum(int(m.get("size", 0)) for m in self.loaded_models()
                   if m.get("name") in ours or m.get("model") in ours)

    # ---- the cache --------------------------------------------------------
    def _key(self, image_png: bytes, question: str) -> str:
        digest = hashlib.sha256()
        digest.update(image_png)
        digest.update(b"\x00")
        digest.update(question.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(self.model.encode("utf-8"))   # a new model, a new answer
        return digest.hexdigest()

    def _path(self, key: str) -> Path:
        # two-level fan-out, so a long session does not put ten thousand files
        # in one directory
        return self.cache_dir / key[:2] / f"{key}.txt"

    def _read_cache(self, key: str) -> str | None:
        try:
            return self._path(key).read_text(encoding="utf-8")
        except OSError:
            return None

    def _write_cache(self, key: str, text: str) -> None:
        path = self._path(key)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        except OSError:
            pass            # a cache that cannot be written is not an error

    def _keep_sample(self, key: str, image_png: bytes, question: str, text: str) -> None:
        """SAMPLES_DIR/<key>.png + .json (question, answer, model), when it exists."""
        if not SAMPLES_DIR.is_dir():
            return
        try:
            (SAMPLES_DIR / f"{key}.png").write_bytes(image_png)
            (SAMPLES_DIR / f"{key}.json").write_text(json.dumps(
                {"question": question, "answer": text, "model": self.model,
                 "at": time.time()}), encoding="utf-8")
        except OSError:
            pass            # a sample that cannot be written is not an error

    def stats(self) -> str:
        total = self.calls + self.cache_hits
        if not total:
            return "not used yet"
        share = self.cache_hits / total
        return (f"{total} questions, {self.cache_hits} from cache "
                f"({share:.0%} free)")


def _caller() -> str:
    """'module.function' of whoever called VisionModel.ask (scripts by file)."""
    frame = sys._getframe(2)
    return f"{Path(frame.f_code.co_filename).stem}.{frame.f_code.co_name}"


def usage(cache_dir: Path | str = CACHE_DIR, days: float = 7.0,
          now: float | None = None) -> str:
    """The last `days` of questions per caller, most first, in plain words."""
    since = (now if now is not None else time.time()) - days * 86400
    asked: dict[str, list] = {}
    try:
        lines = (Path(cache_dir) / USAGE_FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            row = json.loads(line)
            if row["at"] < since:
                continue
            n = asked.setdefault(str(row["by"]), [0, 0, 0.0])
            n[0] += 1
            n[1] += bool(row["cached"])
            n[2] += float(row["s"])
        except (ValueError, KeyError, TypeError):
            continue        # a torn last line from a crash
    if not asked:
        return f"Vision model: no questions in the last {days:g} days"
    parts = [f"{by} {n} ({hits} cached, {secs:.0f} s)"
             for by, (n, hits, secs) in sorted(asked.items(), key=lambda kv: -kv[1][0])]
    return f"Vision model, last {days:g} days: " + "; ".join(parts)


def from_settings(settings=None) -> VisionModel:
    """Build a client configured the way the user asked for it.

    This is what makes the `perf.vlm` toggle real rather than decorative. It
    was shipped as a control wired to nothing, which is exactly the thing the
    owner asked not to happen; the settings test now fails if it ever becomes
    ornamental again.
    """
    if settings is None:
        from ..world.settings import Settings
        settings = Settings()
    # ONLY THE MAX AI MODE RUNS IT (world/aimode, ROADMAP AI-N4): it is the
    # one big model, +6.27 GB of graphics memory (measured above).
    on = bool(settings.bool("perf.vlm"))
    allowed = aimode.vision_model_allowed(settings)
    model = VisionModel(
        model=str(settings.get("perf.vlm_model", DEFAULT_MODEL)),
        enabled=on and allowed)
    if on and not allowed:
        model.reason = (f"not used in the {aimode.chosen(settings).capitalize()} "
                        "AI mode (Settings > General)")
    return model
