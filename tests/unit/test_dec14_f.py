"""AJ the first run's server choice and its line; AK the Windows doctor's
kept-game line; AL the doctor's last line; AI the tester guide's ten."""
import inspect
import os
import pathlib

import pytest

import hivemind
from hivemind.cli import doctor, doctor_win as dw
from hivemind.cli.doctor import FAIL, OK, WARN, Check
from hivemind.platform import lastserver
from hivemind.world import serverchoice
from hivemind.platform.win import memory as win_memory

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]


# ---- AK ---------------------------------------------------------------------

def test_one_rule_for_the_line_a_start_wants():
    assert win_memory.need_gb() == win_memory.WIN_SAFE_TO_START_GB
    assert win_memory.need_gb(kept=True) == win_memory.WIN_SAFE_TO_START_GB / 4
    assert "need_gb(kept)" in inspect.getsource(win_memory.check)
    assert "need_gb(game_kept())" in inspect.getsource(dw.read_memory)


def test_the_doctor_uses_the_kept_line_when_a_game_is_kept(monkeypatch):
    seen = win_memory.read()
    if seen.total_gb == 0.0:
        pytest.skip("this PC's memory figures cannot be read")
    monkeypatch.setattr(dw, "game_kept", lambda: True)
    assert dw.read_memory()[2] == win_memory.need_gb(True)
    monkeypatch.setattr(dw, "game_kept", lambda: False)
    assert dw.read_memory()[2] == win_memory.need_gb(False)


def test_one_gb_free_is_short_without_a_kept_game_and_fine_with_one(monkeypatch):
    monkeypatch.setattr(dw, "read_memory", lambda: (1.0, 16.0, win_memory.need_gb(False)))
    assert dw.memory_check().key == doctor.MEMORY_SHORT
    monkeypatch.setattr(dw, "read_memory", lambda: (1.0, 16.0, win_memory.need_gb(True)))
    assert dw.memory_check().status == OK
    monkeypatch.setattr(dw, "read_memory", lambda: (0.3, 16.0, win_memory.need_gb(True)))
    short = dw.memory_check()
    assert short.key == doctor.MEMORY_SHORT and "wants 0.5 GB" in short.fix


def test_the_kept_file_is_the_one_the_start_reads():
    farm = (REPO / "scripts/run_farm.py").read_text(encoding="utf-8")
    assert 'KEPT_SESSION_FILE = ROOT / "var" / "night" / "session.json"' in farm
    assert dw.KEPT_SESSION == ("night", "session.json")


def test_unsure_is_no_kept_game(monkeypatch):
    from hivemind.platform import current

    def boom(*a, **kw):
        raise OSError("no file")
    monkeypatch.setattr(current.kept, "kept_session", boom)
    assert dw.game_kept() is False


# ---- AL ---------------------------------------------------------------------

def last(text):
    return text.strip().splitlines()[-1].strip()


def test_all_well_keeps_its_last_line():
    text = doctor.report([Check("environment", "Roblox", OK, "found"),
                          Check("environment", "antivirus", WARN, "Avast", "a fix")], "windows")
    assert last(text) == "Everything Hivemind needs is here."
    assert doctor.do_not_start([Check("a", "b", WARN, "c")]) == ""


def test_a_fail_makes_the_last_line_name_the_first_thing_to_fix():
    checks = [Check("environment", "Roblox", OK, "found"),
              Check("environment", "Tesseract (reads text)", FAIL, "not found",
                    "install it from\n  the Hivemind installer"),
              Check("state", "settings", FAIL, "broken", "delete the file")]
    text = doctor.report(checks, "windows")
    assert last(text) == ("Do not press Start yet: Tesseract (reads text): install it from "
                          "the Hivemind installer (1 more to fix above.)")
    assert "Everything Hivemind needs is here" not in text


def test_a_fail_with_no_fix_says_its_detail():
    line = doctor.do_not_start([Check("environment", "Roblox", FAIL, "not installed")])
    assert line == "Do not press Start yet: Roblox: not installed"


def test_short_memory_alone_is_the_last_line(monkeypatch):
    monkeypatch.setattr(dw, "read_memory", lambda: (0.5, 16.0, 2.0))
    text = doctor.report([Check("environment", "Roblox", OK, "found"), dw.memory_check()], "windows")
    assert last(text) == ("Do not press Start yet: it will refuse, 0.5 GB free of 16 GB. Close "
                          "something large first (a browser with many tabs, another game).")
    assert "0 to fix" in text


def test_a_fail_comes_before_short_memory():
    checks = [Check("environment", "free memory", WARN, "0.5 GB free of 16 GB", "close",
                    key=doctor.MEMORY_SHORT),
              Check("environment", "Roblox", FAIL, "not installed", "install Roblox")]
    assert doctor.do_not_start(checks).startswith("Do not press Start yet: Roblox: install Roblox")


def test_the_line_is_plain_ascii():
    for checks in ([Check("e", "Roblox", FAIL, "gone", "install it")],
                   [Check("e", "free memory", WARN, "0.5 GB free of 16 GB", "x",
                          key=doctor.MEMORY_SHORT)]):
        assert doctor.do_not_start(checks).isascii()


def test_it_is_the_last_thing_report_adds():
    src = inspect.getsource(doctor.report)
    assert src.rstrip().endswith('return "\\n".join(lines)')
    assert src.index("do_not_start(checks)") > src.index("one_command(checks, family)")


# ---- AJ ---------------------------------------------------------------------

def account_box(values, windows=False, picked=None):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from hivemind.gui.firstrun import AccountBox
    _app = QApplication.instance() or QApplication([])

    class Panel:
        saved: dict = {}

        def set_value(self, key, value):
            self.saved[key] = value
    Panel.values = values
    Panel.saved = {}
    # CS3 (15 Dec): "picked" = server.join in the user's own file; here,
    # in the values given (never this PC's own file)
    picked = "server.join" in values if picked is None else picked
    return AccountBox(Panel(), windows=windows, picked=picked), Panel, _app


def test_the_first_run_has_the_server_choice_with_the_line_under_it():
    from hivemind.gui import theme
    # CHANGED 15 Dec (CS3 blank first pick): a player who never picked starts
    # on the blank, not on "my private server"; one who picked sees the two
    box, panel, _app = account_box({})
    assert [box.server.itemText(i) for i in range(box.server.count())] == [
        serverchoice.PICK_ONE, lastserver.MY_SERVER, lastserver.PUBLIC]
    assert box.server.currentText() == serverchoice.PICK_ONE and box.needs_pick()
    chose, _p, _a = account_box({"server.join": lastserver.MY_SERVER})
    assert [chose.server.itemText(i) for i in range(chose.server.count())] == [
        lastserver.MY_SERVER, lastserver.PUBLIC]
    assert chose.server.currentText() == lastserver.MY_SERVER and not chose.needs_pick()
    assert box.server_hint.text() == ("This needs a Bee Swarm private server of your own; "
                                      "without one pick 'a public server'.")
    assert lastserver.NEEDS_YOUR_OWN[1:] in box.server_hint.text()
    # the same small grey style as the account questions' help lines
    assert box.server_hint.styleSheet() == f"color: {theme.S_DIM}; font-size: 12px;"
    layout = box.layout()
    assert layout.itemAt(layout.count() - 1).widget() is box.server_hint   # directly under
    box.server.setCurrentText(lastserver.PUBLIC)
    assert panel.saved == {"server.join": lastserver.PUBLIC}
    assert "server.join" not in box.inputs        # the ACCOUNT questions are still those three


def test_a_choice_made_in_settings_is_kept_not_overwritten():
    box, panel, _app = account_box({"server.join": lastserver.BY_LINK})
    assert box.server.currentText() == lastserver.BY_LINK and box.server.count() == 3
    assert panel.saved == {}


# ---- AI ---------------------------------------------------------------------

def test_the_guide_opens_before_you_start_with_the_ten_for_both_platforms():
    guide = (REPO / "docs/TESTING.md").read_text(encoding="utf-8")
    at = guide.index("## Before you start")
    ten = guide[at:guide.index("### Your PC", at)]
    rows = [line for line in ten.splitlines() if line.startswith("| ") and line[2].isdigit()]
    assert [r.split("|")[1].strip() for r in rows] == [str(n) for n in range(1, 11)]
    assert all(len(r.split("|")) == 5 for r in rows)             # #, Windows, Linux
    assert "| # | Windows | Linux |" in ten
    assert "Do not press Start yet:" in ten and "this share link" in ten
    assert ten.count("*(from the lead)*") >= 4
    assert f"'{lastserver.PUBLIC}'" in lastserver.NEEDS_YOUR_OWN and '"a public server"' in ten
