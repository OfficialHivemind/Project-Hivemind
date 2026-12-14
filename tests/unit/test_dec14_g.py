"""AN Windows says what the settings fix would write and writes nothing;
AO the share link on the Windows first run; AP "Before you start" in Help,
read from docs/TESTING.md's table."""
import inspect
import os
import pathlib

import pytest

import hivemind
from hivemind.gui import beforestart
from hivemind.platform import gameprefs, lastserver

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]

SETTINGS = """<roblox><Item class="UserGameSettings"><Properties>
<token name="ControlMode">0</token>
<token name="ComputerCameraMovementMode">0</token>
<token name="ComputerMovementMode">0</token>
<int name="PreferredTextSize">3</int>
<token name="SavedQualityLevel">6</token>
<int name="FramerateCap">240</int>
</Properties></Item></roblox>
"""


def settings_file(tmp_path, text=SETTINGS):
    path = tmp_path / "GlobalBasicSettings_13.xml"
    path.write_text(text, encoding="utf-8")
    return path


# ---- AN ---------------------------------------------------------------------

def windows(monkeypatch, names):
    monkeypatch.setattr(gameprefs, "WINDOWS", True)
    monkeypatch.setattr(gameprefs, "WRITES", False)
    monkeypatch.setattr(gameprefs, "process_names", lambda: set(names))


def test_the_game_is_open_when_the_player_is_in_the_process_list(monkeypatch):
    windows(monkeypatch, {"explorer.exe", "robloxplayerbeta.exe"})
    assert gameprefs.game_running() is True
    windows(monkeypatch, {"explorer.exe", "chrome.exe", "robloxstudiobeta.exe"})
    assert gameprefs.game_running() is False            # Studio is not the player


def test_a_process_list_that_cannot_be_read_counts_as_open(monkeypatch):
    windows(monkeypatch, set())

    def boom():
        raise OSError("denied")
    monkeypatch.setattr(gameprefs, "process_names", boom)
    assert gameprefs.game_running() is True


def test_game_closed_it_says_one_line_a_setting_and_writes_nothing(tmp_path, monkeypatch):
    windows(monkeypatch, {"explorer.exe"})
    path = settings_file(tmp_path)
    before = path.read_bytes()
    for fix_on in (False, True):                        # whatever the setting holds
        lines = gameprefs.start_lines(fix_on, path)
        would = [line for line in lines if line.startswith("would set ")]
        assert would == [
            "would set ControlMode 1, with a backup beside it (nothing was written)",
            "would set PreferredTextSize 1, with a backup beside it (nothing was written)"]
        assert not any(line.startswith("fixing them") for line in lines)
        assert lines[0].startswith("BREAKS THE BOT: Shift Lock Switch is off")
        assert any("Graphics Quality is 6" in line for line in lines)   # said, never "would set"
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [path.name]          # no backup, no .tmp


def test_game_open_it_says_no_would_lines(tmp_path, monkeypatch):
    windows(monkeypatch, {"robloxplayerbeta.exe"})
    path = settings_file(tmp_path)
    lines = gameprefs.start_lines(True, path)
    assert not any(line.startswith("would set ") for line in lines)
    assert gameprefs.would_lines(path) == []
    assert [p.name for p in tmp_path.iterdir()] == [path.name]


def test_nothing_wrong_says_nothing_extra(tmp_path, monkeypatch):
    windows(monkeypatch, set())
    right = SETTINGS.replace('ControlMode">0', 'ControlMode">1').replace(
        'TextSize">3', 'TextSize">1').replace('QualityLevel">6', 'QualityLevel">10')
    assert gameprefs.start_lines(True, settings_file(tmp_path, right)) == [
        "all as the bot was measured with"]


def test_would_lines_never_opens_the_file_for_writing():
    src = inspect.getsource(gameprefs.would_lines)
    for word in ("write_text", "copy2", "replace(", "open("):
        assert word not in src
    assert "and WRITES" in inspect.getsource(gameprefs.start_lines)


# ---- AO ---------------------------------------------------------------------

def account_box(values, windows):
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
    return AccountBox(Panel(), windows=windows), Panel, _app


A_LINK = "https://www.roblox.com/share?code=0123456789abcdef0123456789abcdef&type=Server"


def test_windows_first_run_asks_for_the_share_link_masked_and_says_it_is_secret():
    from PySide6.QtWidgets import QLineEdit
    box, panel, _app = account_box({"server.join": lastserver.BY_LINK, "server.link": A_LINK}, windows=True)
    assert [box.server.itemText(i) for i in range(box.server.count())] == [
        lastserver.BY_LINK, lastserver.PUBLIC]
    # a setting still at the schema's default is shown as it is, never changed for them
    default, saved, _a = account_box({}, windows=True)      # dec14-h: what Start will do
    assert default.server.currentText() == lastserver.PUBLIC and default.server.count() == 2
    assert saved.saved == {}
    box, panel, _app = account_box({"server.join": lastserver.BY_LINK, "server.link": A_LINK}, windows=True)
    assert box.link is not None and box.link.echoMode() == QLineEdit.Password
    hint = box.server_hint.text()
    assert hint == lastserver.SHARE_LINK_HOW
    assert "Servers > your private server > Configure > copy the share link" in hint
    assert "keep it secret and never post it" in hint and "'a public server'" in hint
    # beside the server choice: the same row
    row = box.layout().itemAt(box.layout().count() - 2).layout()
    assert [row.itemAt(i).widget() for i in (1, 2)] == [box.server, box.link]
    box.link.setText("  https://www.roblox.com/share?code=abc&type=Server  ")
    box.link.editingFinished.emit()
    assert panel.saved == {"server.link": "https://www.roblox.com/share?code=abc&type=Server"}


def test_linux_first_run_has_no_link_field():
    box, _panel, _app = account_box({}, windows=False)
    assert box.link is None
    assert box.server_hint.text().startswith("This needs a Bee Swarm private server of your own")


def test_the_windows_check_window_uses_the_same_box():
    src = (REPO / "src/hivemind/gui/wincheck.py").read_text(encoding="utf-8")
    assert "from .firstrun import AccountBox" in src and "AccountBox(" in src


# ---- AP ---------------------------------------------------------------------

GUIDE = (REPO / "docs" / "TESTING.md")


def guide_text():
    if not GUIDE.exists():
        pytest.skip("docs/TESTING.md is not in this tree")
    return GUIDE.read_text(encoding="utf-8")


def test_ten_rows_for_each_platform_from_the_guides_table():
    text = guide_text()
    win, linux = beforestart.rows(True, text), beforestart.rows(False, text)
    assert len(win) == len(linux) == 10
    assert win[0].startswith("Close Roblox before you press Start.")
    assert "share link" in win[1] and "share link is not needed" in linux[1]
    assert linux[6] == win[6]
    assert win[5] == linux[5] and "Do not press Start yet:" in win[5]


def test_no_guide_or_no_table_is_no_card_not_a_wrong_one():
    assert beforestart.rows(True, "# a guide\n\n## Install\n| 1 | a | b |\n") == []
    assert beforestart.rows(True, "## Before you start\n\nno table yet\n\n## Next\n| 1 | a | b |\n") == []


def test_the_words_are_not_in_code():
    src = inspect.getsource(beforestart)
    for words in ("Close Roblox", "share link", "safe preset", "Hands off"):
        assert words not in src


def test_html_numbers_and_escapes():
    said = beforestart.as_html(["Close it <now> & run", "second"])
    assert said == "<b>1.</b>&nbsp; Close it &lt;now&gt; &amp; run<br><b>2.</b>&nbsp; second"


def test_the_help_page_shows_the_ten_offscreen(monkeypatch):
    text = guide_text()
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from hivemind.gui import shell
    _app = QApplication.instance() or QApplication([])
    for win in (True, False):
        monkeypatch.setattr(beforestart, "rows", lambda windows=None, t=None, w=win:
                            _rows(w, text))
        page = shell.HelpPage()
        body = page.before_start.body.text()
        assert all(f"<b>{n}.</b>" in body for n in range(1, 11)) and "<b>11.</b>" not in body
        assert ("this share link" in body) is win
        assert any(title == beforestart.TITLE for title, _ in page.terms)


_rows = beforestart.rows


def test_no_guide_means_the_help_page_has_no_card(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from hivemind.gui import shell
    _app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(beforestart, "rows", lambda *a, **kw: [])
    page = shell.HelpPage()
    assert page.before_start is None
    assert not any(title == beforestart.TITLE for title, _ in page.terms)


def test_both_installers_ship_the_guide():
    assert 'Copy-Item $guide (Join-Path $App "docs")' in (
        REPO / "installer/build.ps1").read_text(encoding="utf-8")
    assert 'cp "$SRC/docs/TESTING.md" "$A/docs/"' in (
        REPO / "installer/build-linux.sh").read_text(encoding="utf-8")
