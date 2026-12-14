"""AQ Windows shows what Start will do (never "my private server");
AR the Help card's lines stand alone and are plain text."""
import os
import pathlib
import re

import pytest

import hivemind
from hivemind.gui import beforestart
from hivemind.platform import lastserver
from hivemind.world import serverchoice
from hivemind.platform.lastserver import BY_LINK, BY_NAME, MY_SERVER, NO_LINK_PUBLIC, PUBLIC

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
LINK = "https://www.roblox.com/share?code=0123456789abcdef0123456789abcdef&type=Server"


# ---- AQ ---------------------------------------------------------------------

def test_the_line_is_the_one_asked_for():
    assert NO_LINK_PUBLIC == ("with no share link Start joins a public server: other players "
                              "are there and a free hive is not certain")


def test_what_windows_shows():
    assert lastserver.share_link(LINK) is not None
    assert serverchoice.windows_shows(MY_SERVER, serverchoice.readable_link(LINK)) == (BY_LINK, "")
    assert serverchoice.windows_shows(BY_LINK, serverchoice.readable_link(LINK)) == (BY_LINK, "")
    assert serverchoice.windows_shows(MY_SERVER, serverchoice.readable_link("")) == (PUBLIC, NO_LINK_PUBLIC)
    assert serverchoice.windows_shows(BY_LINK, serverchoice.readable_link("not a link")) == (PUBLIC, NO_LINK_PUBLIC)
    assert serverchoice.windows_shows("", serverchoice.readable_link(None)) == (PUBLIC, NO_LINK_PUBLIC)
    assert serverchoice.windows_shows(PUBLIC, serverchoice.readable_link(LINK)) == (PUBLIC, "")      # their own choice
    # dec14-i: the two not seen on Windows are never shown there
    assert serverchoice.windows_shows(BY_NAME, serverchoice.readable_link("")) == (PUBLIC, NO_LINK_PUBLIC)
    assert serverchoice.windows_shows(lastserver.FOLLOW_ME, serverchoice.readable_link(LINK)) == (BY_LINK, "")


def test_my_private_server_is_not_offered_on_windows_and_no_default_changed():
    assert MY_SERVER not in lastserver.windows_choices()
    assert lastserver.windows_choices() == [BY_LINK, PUBLIC] == list(lastserver.SEEN_ON_WINDOWS)
    for hidden in (BY_NAME, lastserver.FOLLOW_ME):         # still in the schema, for Linux
        assert hidden in lastserver.JOIN_CHOICES
    from hivemind.gui.shell import SCHEMA
    from hivemind.world.settings import defaults
    assert defaults()["server.join"] == MY_SERVER
    assert MY_SERVER in SCHEMA["server.join"][5]


def test_shown_only_changes_the_windows_server_choice(monkeypatch):
    monkeypatch.setattr(serverchoice, "WINDOWS", True)
    assert serverchoice.shown("server.join", MY_SERVER, serverchoice.readable_link("")) == PUBLIC
    assert serverchoice.shown("server.join", MY_SERVER, serverchoice.readable_link(LINK)) == BY_LINK
    assert serverchoice.shown("gui.mode", "Simple") == "Simple"
    monkeypatch.setattr(serverchoice, "WINDOWS", False)
    assert serverchoice.shown("server.join", MY_SERVER, serverchoice.readable_link("")) == MY_SERVER


def test_starts_own_line_says_the_same():
    from hivemind.act import bootstrap
    assert bootstrap.WINDOWS_PUBLIC.startswith(NO_LINK_PUBLIC)
    assert "Settings > Server" in bootstrap.WINDOWS_PUBLIC


def account_box(values):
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
    return AccountBox(Panel(), windows=True), Panel, _app


def items(combo):
    return [combo.itemText(i) for i in range(combo.count())]


def test_first_run_with_no_link_shows_a_public_server_and_the_line():
    box, panel, _app = account_box({})
    assert items(box.server) == [BY_LINK, PUBLIC] and box.server.currentText() == PUBLIC
    assert box.public_note.text() == NO_LINK_PUBLIC[:1].upper() + NO_LINK_PUBLIC[1:] + "."
    layout = box.layout()
    assert layout.itemAt(layout.count() - 1).widget() is box.public_note
    assert panel.saved == {}                                  # showing saved nothing


def test_first_run_with_a_link_shows_this_share_link_and_no_line():
    box, panel, _app = account_box({"server.link": LINK})
    assert box.server.currentText() == BY_LINK and box.public_note is None
    assert items(box.server) == [BY_LINK, PUBLIC] and panel.saved == {}
    named, kept, _a = account_box({"server.join": BY_NAME})
    assert items(named.server) == [BY_LINK, PUBLIC] and named.server.currentText() == PUBLIC
    assert kept.saved == {}                                # shown differently, saved as it was


def test_the_settings_card_on_windows(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QObject
    from PySide6.QtWidgets import QApplication
    from hivemind.gui import shell
    _app = QApplication.instance() or QApplication([])
    saved = []
    monkeypatch.setattr(serverchoice, "WINDOWS", True)
    for link, shows in (("", PUBLIC), (LINK, BY_LINK)):
        monkeypatch.setattr(shell, "has_saved_link", lambda link=link: bool(link))
        card = shell.SettingCard("server.join", "Which server", MY_SERVER,
                                 lambda k, v: saved.append((k, v)), QObject())
        assert items(card.control) == [BY_LINK, PUBLIC]
        assert card.control.currentText() == shows
    assert saved == []
    monkeypatch.setattr(serverchoice, "WINDOWS", False)
    card = shell.SettingCard("server.join", "Which server", MY_SERVER, lambda k, v: None, QObject())
    assert MY_SERVER in items(card.control) and card.control.currentText() == MY_SERVER


def test_the_settings_pages_go_through_the_same_two_functions():
    for name in ("src/hivemind/gui/shell.py", "src/hivemind/gui/panels/settings.py"):
        src = (REPO / name).read_text(encoding="utf-8")
        assert "serverchoice.windows_choices(choices)" in src and "serverchoice.shown(" in src
    assert "serverchoice.windows_shows(" in (
        REPO / "src/hivemind/gui/shell.py").read_text(encoding="utf-8")


# ---- AR ---------------------------------------------------------------------

def guide():
    path = REPO / "docs" / "TESTING.md"
    if not path.exists():
        pytest.skip("docs/TESTING.md is not in this tree")
    return path.read_text(encoding="utf-8")


def test_every_line_is_plain_text_and_stands_alone():
    text = guide()
    for windows in (True, False):
        lines = beforestart.rows(windows, text)
        assert len(lines) == 10
        for line in lines:
            assert "**" not in line and "`" not in line and "*(" not in line
            assert "from the lead" not in line
            assert not re.match(r"(?i)the same\b", line) and len(line) > 60


def test_the_table_is_still_the_one_source():
    text = guide()
    table = text[text.index("## Before you start"):text.index("### Your PC")]
    flat = beforestart.plain(table.replace("|", " "))
    for windows in (True, False):
        for line in beforestart.rows(windows, text):
            assert line in flat
    assert table.count("*(from the lead)*") >= 4          # the file still says who checked


def test_plain():
    assert beforestart.plain('**Close** `x`  now. *(from the lead)*') == "Close x now."


def test_the_guide_says_windows_has_two_choices():
    limits = guide()
    limits = limits[limits.index("## Known limits today"):]
    assert "Windows offers two server choices only" in limits
    assert "A named server" in limits and "follow me" in limits


# ---- dec14-i: what the window shows is what target() does ---------------------

def test_on_windows_a_saved_link_is_joined_with_the_choice_left_at_its_default():
    never = lambda server: False
    t = lastserver.target(MY_SERVER, LINK, failed=never, windows=True)
    assert t.server is not None and not t.public and "share link" in t.said
    assert LINK not in t.said and "0123456789abcdef" not in t.said        # the digest only
    same = lastserver.target(BY_LINK, LINK, failed=never, windows=True)
    assert (t.server, t.said) == (same.server, same.said)
    # no link: as before, nothing to join by (Start then says NO_LINK_PUBLIC)
    assert lastserver.target(MY_SERVER, "", windows=True).server is None
    # Linux is as it was: the drawer, their own server
    own = lastserver.target(MY_SERVER, LINK, failed=never, windows=False)
    assert own.server is None and own.said == "joining your own private server"


def test_shown_and_done_agree_for_every_choice_on_windows():
    never = lambda server: False
    for join in (MY_SERVER, BY_LINK, PUBLIC):
        for link in ("", LINK):
            shows, _line = serverchoice.windows_shows(join, serverchoice.readable_link(link))
            t = lastserver.target(join, link, failed=never, windows=True)
            by_link = t.server is not None
            assert shows == (BY_LINK if by_link else PUBLIC), (join, bool(link))


# ---- dec14-j: the words live where the GUI may import them --------------------

def test_one_definition_two_names():
    for name in ("MY_SERVER", "BY_LINK", "BY_NAME", "FOLLOW_ME", "PUBLIC", "JOIN_CHOICES",
                 "NEEDS_YOUR_OWN", "NO_PRIVATE_SERVER", "NO_LINK_PUBLIC", "SHARE_LINK_HOW",
                 "LINK_DID_NOT_JOIN", "SEEN_ON_WINDOWS", "windows_choices", "windows_shows",
                 "shown", "readable_link"):
        assert getattr(lastserver, name) is getattr(serverchoice, name), name
    source = (REPO / "src/hivemind/platform/lastserver.py").read_text(encoding="utf-8")
    assert 'MY_SERVER, BY_LINK, BY_NAME, FOLLOW_ME = (' not in source     # not written twice
    assert "re.search(" not in source.split("def share_link")[1].split("\ndef ")[0]
    assert "_words.LINK_CODE_LONG.search(" in source and "_words.LINK_CODE.search(" in source


def test_readable_link_agrees_with_the_parser_and_keeps_nothing():
    long = "https://www.roblox.com/games/1537690962?privateServerLinkCode=12345678901234567890"
    for text in (LINK, long, "0123456789abcdef0123456789abcdef", "", None, "not a link",
                 "https://www.roblox.com/share?code=short&type=Server"):
        assert serverchoice.readable_link(text) is (lastserver.share_link(text) is not None)


def test_no_gui_file_imports_the_platform_for_this():
    for path in (REPO / "src/hivemind/gui").rglob("*.py"):
        assert "lastserver" not in path.read_text(encoding="utf-8"), path.name
