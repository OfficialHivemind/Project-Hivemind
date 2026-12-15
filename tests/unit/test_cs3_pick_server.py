"""ROADMAP 18c CS3, the blank first pick (the lead, 15 Dec 2026).

A new Linux player with no Bee Swarm private server met the default
"my private server" only when the Servers drawer failed, after Sober had
launched. Now, until their own settings file holds `server.join`, the
first-run server choice starts on a blank, Check and start refuses on it,
and the doctor says WARN. Windows is unchanged.
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from hivemind.cli import doctor                                  # noqa: E402
from hivemind.world import serverchoice                          # noqa: E402
from hivemind.world import settings as settings_mod              # noqa: E402
from hivemind.world.serverchoice import (MY_SERVER, NEEDS_YOUR_OWN, PICK_ONE,  # noqa: E402
                                         PICK_SERVER_FIRST, PUBLIC)


# ---- "never picked" is the user's own file -----------------------------------

def test_stored_keys_reads_only_the_file(tmp_path):
    path = tmp_path / "settings.yaml"
    assert settings_mod.stored_keys(path) == frozenset()            # no file
    path.write_text("server.join: a public server\nhive.bees: 12\n", encoding="utf-8")
    assert settings_mod.stored_keys(path) == {"server.join", "hive.bees"}
    path.write_text("hive.bees: 12\n", encoding="utf-8")
    assert "server.join" not in settings_mod.stored_keys(path)     # defaults don't count
    path.write_text("- a\n- list\n", encoding="utf-8")
    assert settings_mod.stored_keys(path) == frozenset()            # not a mapping
    path.write_text("server.join: [unclosed\n", encoding="utf-8")
    assert settings_mod.stored_keys(path) == frozenset()            # unreadable


def test_the_words():
    assert PICK_ONE not in serverchoice.JOIN_CHOICES
    assert PICK_SERVER_FIRST.startswith("Pick which server Start joins")
    assert NEEDS_YOUR_OWN in PICK_SERVER_FIRST and MY_SERVER in PICK_SERVER_FIRST


# ---- the first-run box -------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class Panel:
    """The main window's settings panel as the box uses it."""

    def __init__(self, values=None):
        self.values = dict(values or {})
        self.saved = {}

    def set_value(self, key, value):
        self.saved[key] = value


def box_for(values=None, windows=False, picked=False):
    from hivemind.gui.firstrun import AccountBox
    panel = Panel(values)
    return AccountBox(panel, windows=windows, picked=picked), panel


def items(box):
    return [box.server.itemText(i) for i in range(box.server.count())]


def test_never_picked_on_linux_starts_blank_and_saves_nothing(app):
    box, panel = box_for()
    assert items(box) == [PICK_ONE, MY_SERVER, PUBLIC]
    assert box.server.currentText() == PICK_ONE and box.needs_pick()
    assert panel.saved == {}


def test_picking_either_saves_it_as_before(app):
    for choice in (MY_SERVER, PUBLIC):
        box, panel = box_for()
        box.server.setCurrentText(choice)
        assert panel.saved == {"server.join": choice} and not box.needs_pick()


def test_going_back_to_the_blank_saves_nothing_and_asks_again(app):
    box, panel = box_for()
    box.server.setCurrentText(PUBLIC)
    box.server.setCurrentText(PICK_ONE)
    assert panel.saved == {"server.join": PUBLIC} and box.needs_pick()


def test_a_player_who_picked_sees_no_blank(app):
    box, panel = box_for({"server.join": PUBLIC}, picked=True)
    assert items(box) == [MY_SERVER, PUBLIC] and box.server.currentText() == PUBLIC
    assert not box.needs_pick() and panel.saved == {}


def test_windows_is_unchanged(app):
    box, _panel = box_for(windows=True, picked=False)
    assert PICK_ONE not in items(box) and not box.needs_pick()


def test_picked_comes_from_the_users_own_file(app, monkeypatch):
    from hivemind.gui.firstrun import AccountBox
    monkeypatch.setattr(settings_mod, "stored_keys", lambda path=None: frozenset())
    assert AccountBox(Panel(), windows=False).needs_pick()
    monkeypatch.setattr(settings_mod, "stored_keys",
                        lambda path=None: frozenset({"server.join"}))
    assert not AccountBox(Panel({"server.join": MY_SERVER}), windows=False).needs_pick()
    # a stand-in window with no settings has nothing to save, so nothing to ask
    monkeypatch.setattr(settings_mod, "stored_keys", lambda path=None: frozenset())
    assert not AccountBox(None, windows=False).needs_pick()


# ---- Check and start ---------------------------------------------------------

def first_run(app, tmp_path, monkeypatch, picked):
    from PySide6.QtCore import QObject, Signal
    from hivemind.gui import firstrun
    from hivemind.gui.panels.liveview import LiveView

    class Main(QObject):
        event_received = Signal(object)

        def __init__(self):
            super().__init__()
            self.bridge = self
            self.live = LiveView()
            self.settings = Panel({"server.join": MY_SERVER} if picked else {})
            self.starts = 0

        def send(self, event):
            return True

        def _start(self):
            self.starts += 1

    monkeypatch.setattr(settings_mod, "stored_keys",
                        lambda path=None: frozenset({"server.join"} if picked else ()))
    monkeypatch.setattr(firstrun.os, "name", "posix")
    main = Main()
    ran = []
    win = firstrun.FirstRunWindow(main, marker=tmp_path / "first-run-passed",
                                  run_text=lambda argv: "", runner=object,
                                  doctor_run=lambda: ran.append(1) or [])
    return win, main, ran


def test_check_and_start_refuses_on_the_blank(app, tmp_path, monkeypatch):
    win, main, ran = first_run(app, tmp_path, monkeypatch, picked=False)
    try:
        assert not win.check_and_start()
        assert win.start.status.text() == PICK_SERVER_FIRST
        assert NEEDS_YOUR_OWN in win.log.toPlainText()
        assert ran == [] and main.starts == 0               # no doctor, no start
        assert not (tmp_path / "first-run-passed").exists()
        win.account.server.setCurrentText(PUBLIC)
        assert main.settings.saved == {"server.join": PUBLIC}
        assert win.check_and_start() and main.starts == 1
    finally:
        win.close()


def test_check_and_start_unchanged_for_a_player_who_picked(app, tmp_path, monkeypatch):
    win, main, ran = first_run(app, tmp_path, monkeypatch, picked=True)
    try:
        assert win.check_and_start() and ran == [1] and main.starts == 1
    finally:
        win.close()


# ---- the doctor ---------------------------------------------------------------

def doctor_line(monkeypatch, values, stored):
    class Fake:
        problems = []

        def get(self, key, fallback=None):
            return values.get(key, fallback)
    monkeypatch.setattr(settings_mod, "Settings", Fake)
    monkeypatch.setattr(settings_mod, "stored_keys", lambda path=None: frozenset(stored))
    monkeypatch.setattr(doctor, "WINDOWS", False)
    return next(c for c in doctor.state() if c.name == "which server it joins")


def test_doctor_warns_while_never_picked_with_no_other_way_in(monkeypatch):
    line = doctor_line(monkeypatch, {}, ())
    assert line.status == doctor.WARN
    assert NEEDS_YOUR_OWN in line.detail and "Settings > Server" in line.fix


def test_doctor_ok_once_picked_or_with_another_way_in(monkeypatch):
    assert doctor_line(monkeypatch, {"server.join": MY_SERVER},
                       {"server.join"}).status == doctor.OK
    assert doctor_line(monkeypatch, {"account.follow_user": "12345"}, ()).status == doctor.OK
    link = "https://www.roblox.com/share?code=0123456789abcdef0123456789abcdef&type=Server"
    assert doctor_line(monkeypatch, {"account.share_link": link}, ()).status == doctor.OK


def test_a_follow_user_must_be_a_user_id_as_run_farm_reads_it(monkeypatch):
    assert doctor_line(monkeypatch, {"account.follow_user": "a-name"}, ()).status == doctor.WARN
