"""U11 / TG7: milestones and what needs the owner as pop-ups in Simple mode
(gui/simple). Off by default; on screen only -- nothing is sent anywhere.
Offscreen; no real settings file, no bot, no game."""
from __future__ import annotations

import os
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from hivemind.gui import simple  # noqa: E402
from hivemind.telemetry import milestones  # noqa: E402
from hivemind.telemetry.events import Log, Question  # noqa: E402
from hivemind.world import settings as schema  # noqa: E402

APP = QApplication.instance() or QApplication([])

# the lines telemetry/milestones.Recorder.record narrates, one per kind
LINES = {
    "honey": "progress proof: honey: 1,000,000,000 honey (HUD 1,234,567,890) (proven, frame kept)",
    "gifted": "progress proof: gifted: gifted Shocked Bee (proven, frame kept)",
    "bees": "progress proof: bees: 24 -> 25 bees (likely, no frame)",
    "field_gate": "progress proof: field_gate: pepper patch (35 bees) (proven, frame kept)",
    "badge": "progress proof: badge: 2 (likely, no frame)",
}
WORDS = {
    "honey": ("Honey milestone", "1B honey reached"),
    "gifted": ("New gifted bee", "a gifted Shocked Bee"),
    "bees": ("The hive grew", "25 bees now (it had 24)"),
    "field_gate": ("New field unlocked", "Pepper Patch, open from 35 bees"),
    "badge": ("Badges collected", "2 complete badges claimed"),
}


@pytest.fixture
def no_sending(monkeypatch):
    """Anything that would leave the screen fails the test."""
    calls = []
    from hivemind.platform import notify
    monkeypatch.setattr(notify, "owner_alert", lambda *a, **k: calls.append(("notify", a)))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: calls.append(("run", a)))
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: calls.append(("popen", a)))
    return calls


def _page(tmp_path, monkeypatch, **settings):
    monkeypatch.setattr(simple, "can_animate", lambda _w: True)
    page = simple.SimplePage(settings=settings, var_root=tmp_path)
    shown = []
    page.picture.toasts.push = shown.append
    return page, shown


def _proof(kind):
    return Log(message=LINES[kind], source="goals")


def test_both_settings_exist_ship_off_and_stay_out_of_presets():
    d = schema.defaults()
    for key in simple.TOAST_KEYS:
        assert d[key] is False
        assert key in schema.NOT_IN_PRESETS
        assert "nothing is sent" in schema.describe(key)
        assert schema.takes_effect(key) == "at its next use"


def test_off_by_default_shows_nothing(tmp_path, monkeypatch, no_sending):
    page, shown = _page(tmp_path, monkeypatch)
    for kind in LINES:
        page.handle(_proof(kind))
    page.handle(Question(id="q1", question="Which hive slot do you have?"))
    page.handle(Log(message="game update? the game may have updated: x — safe mode",
                    source="readhealth"))
    assert shown == [] and no_sending == []


@pytest.mark.parametrize("kind", sorted(LINES))
def test_on_shows_each_milestone_in_its_words_once(tmp_path, monkeypatch, no_sending, kind):
    page, shown = _page(tmp_path, monkeypatch, **{simple.MILESTONE_TOASTS: True})
    page.handle(_proof(kind))
    page.handle(_proof(kind))                       # a repeat: one moment, one pop-up
    assert [(t.kind, t.title, t.body) for t in shown] == [("milestone", *WORDS[kind])]
    assert no_sending == []


def test_the_proof_line_is_the_recorders_own(tmp_path):
    said = []
    rec = milestones.Recorder(tmp_path, emit=said.append)
    rec.record("honey", "1,000,000,000 honey (HUD 1,000,000,123)", "the HUD")
    rec.record("gifted", "gifted Shocked Bee", "the bee menu", frame="")
    got = [simple.milestone_of(Log(message=s)) for s in said]
    assert [(t.title, t.body) for t in got] == [WORDS["honey"], WORDS["gifted"]]


def test_purchases_and_other_kinds_never_pop_up_as_milestones(tmp_path, monkeypatch):
    page, shown = _page(tmp_path, monkeypatch, **{simple.MILESTONE_TOASTS: True,
                                                  simple.NEEDS_YOU_TOASTS: True})
    for kind, what in (("bought", "Hive Slot for 2.0B Honey"),
                       ("goal_ready", "Hive Slot (bee 40)"), ("baseline", "1 bees"),
                       ("hatched", "basic egg"), ("quest", "Black Bear"),
                       ("crafted", "7 Blue Extract"), ("jelly", "Shocked Bee")):
        assert simple.milestone_toast(kind, what) is None
        page.handle(Log(message=f"progress proof: {kind}: {what} (proven, frame kept)"))
    assert [t for t in shown if t.kind == "milestone"] == []


def test_needs_you_on_shows_a_question_and_safe_mode(tmp_path, monkeypatch, no_sending):
    page, shown = _page(tmp_path, monkeypatch, **{simple.NEEDS_YOU_TOASTS: True})
    page.handle(Question(id="q1", question="Which hive slot do you have?"))
    page.handle(Question(id="q1", question="Which hive slot do you have?"))   # a repeat
    page.handle(Question(id="d1", question="Counted the Hive Slot as bought", decided=True))
    page.handle(Log(message="game update? the game may have updated: honey digits 9/9 "
                            "failed in 10 min — safe mode", source="readhealth"))
    assert [(t.kind, t.title, t.body) for t in shown] == [
        ("needs_you", "A question for you",
         "Which hive slot do you have? (answer it on the Advanced page)"),
        ("needs_you", "Hivemind needs you",
         "Its reads are failing, so the game may have updated; it went into safe "
         "mode until you look (the Advanced page)")]
    # the milestone setting is separate: still off
    page.handle(_proof("honey"))
    assert len(shown) == 2
    assert no_sending == []


def test_a_setting_turned_on_in_the_window_reaches_simple(tmp_path, monkeypatch):
    page, shown = _page(tmp_path, monkeypatch)
    page.handle(_proof("honey"))
    page.setting_changed(simple.MILESTONE_TOASTS, True)
    page.handle(_proof("gifted"))
    assert [t.title for t in shown] == ["New gifted bee"]
    page.setting_changed(simple.MILESTONE_TOASTS, False)
    page.handle(_proof("bees"))
    assert len(shown) == 1
    # and the window forwards the gui.* key (it returns early for gui.* keys)
    import inspect
    from hivemind.gui import window
    src = inspect.getsource(window.MainWindow)
    assert "elif key in TOAST_KEYS:" in src


def test_toasts_go_through_the_privacy_gate(tmp_path, monkeypatch):
    page, shown = _page(tmp_path, monkeypatch, **{simple.NEEDS_YOU_TOASTS: True,
                                                  "stream.private_words": "Zebrafoo"})
    page.handle(Question(id="q2", question="Is Zebrafoo your friend?"))
    assert shown and all("Zebrafoo" not in f"{t.title} {t.body}" for t in shown)


def test_nothing_in_simple_can_send():
    """gui/simple imports nothing that sends, and calls no alert."""
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(simple))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names |= {node.module or ""} | {a.name for a in node.names}
        elif isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.Call):
            f = node.func
            names.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
    for word in ("notify", "owner_alert", "telegram", "telegram_alerts", "requests",
                 "urllib", "socket", "http", "subprocess", "send_photo", "send"):
        assert not any(word == n or n.endswith("." + word) for n in names), word


@pytest.mark.parametrize("what", ["gifted shocked bee", "gifted shocked_bee",
                                  "gifted Shocked Bee", "shocked bee"])
def test_a_gifted_bee_is_named_in_title_case(what):
    """var/bees.json may hold the name lowercase: the pop-up says it as the
    game does, "Shocked Bee"."""
    got = simple.milestone_toast("gifted", what)
    assert (got.title, got.body) == ("New gifted bee", "a gifted Shocked Bee")
