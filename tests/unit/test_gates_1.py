"""Two things the first Windows run (14 Dec 2026) asked for:

* Q. Start refuses, before Roblox opens, when nothing can read the game's
  text (cli/textgate, asked of the doctor's own Tesseract checks);
* R. the first failed counter read of each kind in a run keeps its frame and
  the text read (telemetry/badreads, hooked into brain/farm.HudReader).
"""
import pathlib

import cv2
import numpy as np
import pytest

import hivemind
from hivemind.brain.farm import HudReader, Read, Reading
from hivemind.cli import doctor, doctor_win, textgate
from hivemind.cli.doctor import FAIL, OK, WARN, Check
from hivemind.telemetry import badreads
from hivemind.telemetry.badreads import BadReadKeeper
from hivemind.vision import digits

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
FIXTURES = REPO / "tests/fixtures/screens"


# ---- Q. the Tesseract gate at Start --------------------------------------

def test_no_tesseract_refuses_in_one_sentence_with_the_fix():
    said = textgate.refusal([Check("environment", "Tesseract (reads text)", FAIL,
                                   "not found", "reinstall Hivemind", key="tesseract")])
    assert said.startswith("Tesseract, the program Hivemind reads the game's text with")
    assert "'Claim Hive'" in said and "To fix it: reinstall Hivemind." in said
    assert "\n" not in said


def test_a_missing_language_file_refuses_too():
    said = textgate.refusal([
        Check("environment", "Tesseract (reads text)", OK, "/usr/bin/tesseract"),
        Check("environment", "Tesseract's afr language", FAIL, "not installed",
              "sudo pacman -S tesseract-data-afr", key="afr")])
    assert "language file" in said and "(afr)" in said
    assert "sudo pacman -S tesseract-data-afr" in said


def test_a_working_reader_and_a_warning_both_start():
    fine = [Check("environment", "Tesseract (reads text)", OK, "x"),
            Check("environment", "Tesseract's afr language", OK, "y")]
    assert textgate.refusal(fine) == ""
    # the tsv config is amulets only: a warning, never a refusal
    assert textgate.refusal(fine + [Check("environment", "Tesseract's tsv config",
                                          WARN, "missing")]) == ""


def test_a_check_that_cannot_run_never_stops_a_start(monkeypatch):
    def broken(windows=None):
        raise OSError("no such platform")
    monkeypatch.setattr(textgate, "checks", broken)
    assert textgate.refusal() == ""


def test_the_gate_asks_the_windows_doctor_on_windows(monkeypatch, tmp_path):
    monkeypatch.setattr(doctor_win, "BUNDLED", tmp_path / "tesseract" / "tesseract.exe")
    monkeypatch.setattr(doctor_win, "which", lambda name: None)
    found = textgate.checks(windows=True)
    assert [(c.key, c.status) for c in found] == [("tesseract", FAIL)]
    assert "reinstall Hivemind" in textgate.refusal(found)


def test_the_gate_asks_the_linux_doctor_on_linux(monkeypatch):
    monkeypatch.setattr(doctor, "distro", lambda: "arch")
    monkeypatch.setattr(doctor, "which", lambda name: None)
    found = textgate.checks(windows=False)
    assert [(c.key, c.status) for c in found] == [("tesseract", FAIL)]
    assert "tesseract" in textgate.refusal(found)

    monkeypatch.setattr(doctor, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(doctor, "_output", lambda argv: "List of languages:\neng\n")
    assert [(c.key, c.status) for c in textgate.checks(windows=False)] == [
        ("", OK), ("afr", FAIL)]
    monkeypatch.setattr(doctor, "_output", lambda argv: "afr\neng\n")
    assert textgate.refusal(textgate.checks(windows=False)) == ""


def test_the_doctor_still_lists_tesseract_through_the_shared_check(monkeypatch):
    monkeypatch.setattr(doctor, "which", lambda name: None)
    names = [c.name for c in doctor.environment("arch", "labwc")]
    assert names.count("Tesseract (reads text)") == 1
    assert "Tesseract's afr language" not in names      # only asked of an installed one


def test_start_asks_the_gate_before_roblox_opens():
    farm = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")
    gate = farm.index("unread = textgate.refusal()")
    assert farm.index('STOP.cause("game settings"') < gate < farm.index("=== bootstrap ===")
    after = farm[gate:gate + 400]
    assert 'print(f"  not starting: {unread}"' in after
    assert 'STOP.cause("no text reader", unread)' in after
    assert "return GAME_GUARD_EXIT" in after           # the watchdog does not relaunch on it
    assert "no text reader" in (REPO / "src/hivemind/telemetry/runend.py").read_text(
        encoding="utf-8")


# ---- R. the frame of a failed counter read --------------------------------

def picture(value=40):
    return np.full((90, 160, 3), value, np.uint8)


def keeper(tmp_path, **kw):
    kw.setdefault("allowed", lambda path: True)
    return BadReadKeeper(tmp_path / "badreads", stamp="20261214-123456", **kw)


def test_the_first_of_each_kind_is_kept_with_the_text_read(tmp_path):
    said = []
    k = keeper(tmp_path, say=said.append)
    path = k.keep("pollen-unreadable", picture(), "605/13,1?7,071", 0.41)
    assert path == tmp_path / "badreads/20261214-123456/pollen-unreadable.jpg"
    assert cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), 1).shape == (90, 160, 3)
    words = path.with_suffix(".txt").read_text(encoding="utf-8")
    assert "text read: '605/13,1?7,071'" in words and "confidence: 0.41" in words
    assert len(said) == 1 and "'605/13,1?7,071' at confidence 0.41" in said[0]
    assert str(path) in said[0]


def test_one_frame_per_kind_per_run_not_every_read(tmp_path):
    k = keeper(tmp_path)
    assert k.keep("pollen-unreadable", picture(), "1?", 0.3) is not None
    assert k.keep("pollen-unreadable", picture(200), "2?", 0.3) is None
    assert k.keep("honey-unreadable", picture(), "8,8?6", 0.5) is not None
    assert k.keep("no-hud", picture(), note="met while reading pollen") is not None
    assert k.keep("no-hud", picture()) is None
    out = tmp_path / "badreads/20261214-123456"
    assert sorted(p.name for p in out.iterdir()) == [
        "honey-unreadable.jpg", "honey-unreadable.txt", "no-hud.jpg", "no-hud.txt",
        "pollen-unreadable.jpg", "pollen-unreadable.txt"]
    assert "text read: '1?'" in (out / "pollen-unreadable.txt").read_text(encoding="utf-8")
    assert "note: met while reading pollen" in (out / "no-hud.txt").read_text(encoding="utf-8")
    assert set(k.kept) == set(badreads.KINDS)


def test_a_write_that_fails_keeps_nothing_and_tries_the_next_read(tmp_path):
    answers = [None, b"\xff\xd8jpeg"]
    k = keeper(tmp_path, encode=lambda frame: answers.pop(0))
    assert k.keep("no-hud", picture()) is None and "no-hud" not in k.kept
    assert k.keep("no-hud", picture()) is not None

    def explodes(frame):
        raise RuntimeError("encoder gone")
    assert keeper(tmp_path, encode=explodes).keep("no-hud", picture()) is None
    assert keeper(tmp_path).keep("no-hud", None) is None          # no frame, no file


def test_a_low_disk_keeps_nothing(tmp_path):
    k = keeper(tmp_path, allowed=lambda path: False)
    assert k.keep("no-hud", picture()) is None
    assert not (tmp_path / "badreads").exists()


def test_old_runs_are_pruned_to_the_newest(tmp_path, monkeypatch):
    monkeypatch.setattr(badreads, "KEEP_RUNS", 3)
    root = tmp_path / "badreads"
    for n in range(5):
        (root / f"20261201-00000{n}").mkdir(parents=True)
        (root / f"20261201-00000{n}" / "no-hud.jpg").write_bytes(b"x")
    keeper(tmp_path).keep("no-hud", picture())
    assert sorted(p.name for p in root.iterdir()) == [
        "20261201-000003", "20261201-000004", "20261214-123456"]


class Kept:
    def __init__(self):
        self.calls = []

    def keep(self, kind, frame, text="", score=None, note=""):
        self.calls.append((kind, frame, text, score, note))


def image(name):
    if not (FIXTURES / f"{name}.png").exists():      # the public repo ships no screenshots
        pytest.skip(f"no {name}.png here")
    found = cv2.imread(str(FIXTURES / f"{name}.png"))
    assert found is not None, f"missing fixture {name}.png"
    return found


@pytest.fixture(scope="module")
def templates():
    return digits.TemplateSet.load(REPO / "data/templates/digits")


def test_a_good_read_of_a_real_frame_keeps_nothing(templates):
    reader = HudReader(lambda: image("in_game"), templates)
    reader.keeper = Kept()
    assert reader.pollen().state is Read.OK and reader.honey().state is Read.OK
    assert reader.keeper.calls == []


def test_a_frame_with_no_hud_is_handed_to_the_keeper(templates):
    black = np.zeros((1080, 1920, 3), np.uint8)
    reader = HudReader(lambda: black, templates)
    reader.keeper = Kept()
    assert reader.pollen().state is Read.NO_HUD
    (kind, frame, text, score, note), = reader.keeper.calls
    assert kind == "no-hud" and frame is black and note == "met while reading pollen"


def test_an_unreadable_counter_hands_over_its_frame_and_text(templates):
    shown = image("in_game")

    class Unreadable(HudReader):
        def _read(self, region, fraction):
            self._looked = shown
            return Reading(Read.UNREADABLE, text="60?/13,107,071" if fraction else "8,8?6",
                           score=0.42)

    reader = Unreadable(lambda: shown, templates)
    reader.keeper = Kept()
    assert reader.pollen().state is Read.UNREADABLE
    assert reader.honey().state is Read.UNREADABLE
    assert [(c[0], c[2], c[3]) for c in reader.keeper.calls] == [
        ("pollen-unreadable", "60?/13,107,071", 0.42), ("honey-unreadable", "8,8?6", 0.42)]
    assert all(c[1] is shown for c in reader.keeper.calls)


def test_a_keeper_that_raises_never_changes_the_reading(templates):
    class Broken:
        def keep(self, *a, **kw):
            raise OSError("disk gone")

    black = np.zeros((1080, 1920, 3), np.uint8)
    reader = HudReader(lambda: black, templates)
    reader.keeper = Broken()
    assert reader.pollen().state is Read.NO_HUD
    assert HudReader(lambda: black, templates).pollen().state is Read.NO_HUD   # no keeper


def test_run_farm_gives_the_farm_loops_reader_a_keeper():
    farm = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")
    at = farm.index("hud = HudReader(cap.capture, templates)")
    assert 'hud.keeper = BadReadKeeper(ROOT / "var" / "badreads"' in farm[at:at + 500]
