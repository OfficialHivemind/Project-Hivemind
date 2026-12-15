"""The small fixes from the first-hour audit (docs/team/first-hour-audit.md):
places where a new public-server player met words or a check written for the
owner's private server."""
from __future__ import annotations

from pathlib import Path

import hivemind
from hivemind.cli import doctor
from hivemind.platform import lastserver
from hivemind.world import serverchoice

REPO = Path(hivemind.__file__).resolve().parents[2]
RUN_FARM = REPO / "scripts" / "run_farm.py"


# F1: a public server is known by where Start went, not only by the setting.

def test_a_public_choice_or_hop_is_public():
    assert lastserver.lands_public(True, False, None, windows=False)
    assert lastserver.lands_public(False, True, None, windows=False)


def test_windows_with_nothing_to_join_by_is_public():
    """The safe first-run preset's "this share link" with no link saved: Start
    joins a public server there (act/bootstrap.WINDOWS_PUBLIC)."""
    target = lastserver.target(serverchoice.BY_LINK, "", "", windows=True)
    assert target.server is None and not target.public       # what the setting says
    assert lastserver.lands_public(target.public, False, target.server, windows=True)


def test_a_share_link_or_the_drawer_is_private():
    link = lastserver.share_link("https://www.roblox.com/share?code=" + "a" * 32 + "&type=Server")
    assert link is not None
    assert not lastserver.lands_public(False, False, link, windows=True)
    assert not lastserver.lands_public(False, False, link, windows=False)
    # Linux with nothing set: the Servers drawer's own private Join
    assert not lastserver.lands_public(False, False, None, windows=False)


def test_a_last_server_that_was_public_is_public():
    public = lastserver.LastServer(job="j", request="RequestGame", at=0.0, log="x")
    private = lastserver.LastServer(job="j", request="RequestPrivateGame", at=0.0, log="x")
    assert lastserver.lands_public(False, False, public, windows=False)
    assert not lastserver.lands_public(False, False, private, windows=False)


def test_a_kept_game_is_left_to_the_setting():
    """A kept game's join is not recorded: lands_public does not guess."""
    assert not lastserver.lands_public(False, False, None, windows=True, attached=True)


def test_run_farm_asks_where_start_went_for_the_ramp_reading():
    text = RUN_FARM.read_text(encoding="utf-8")
    assert "on_public = (lastserver.lands_public(public_join, public_hop, server," in text
    assert "            if on_public:\n                journey.slot_readings_untrusted" in text
    # the old test, the setting alone, is no longer the ramp's
    assert ('if str(settings.get("server.join") or "") == lastserver.PUBLIC:\n'
            '                journey.slot_readings_untrusted') not in text


# F2: the "disconnect:" line says where the next start really goes.

def test_next_start_words():
    assert serverchoice.next_start(False) == "rejoins your private server"
    said = serverchoice.next_start(True)
    assert "public server" in said and "private" not in said
    assert lastserver.next_start is serverchoice.next_start


def test_run_farm_disconnect_lines_follow_the_server():
    text = RUN_FARM.read_text(encoding="utf-8")
    start = text.index("next_after_loss = {")
    block = text[start:text.index("\n        }\n", start)]
    assert "rejoins your private server" not in block
    assert block.count("lastserver.next_start(on_public)") == 2


# F3: the doctor's no-link line on Windows says what Start does there.

def _first_state_line(monkeypatch, values, windows):
    from hivemind.world import settings as settings_mod

    class Fake:
        problems = []

        def get(self, key, fallback=None):
            return values.get(key, fallback)
    monkeypatch.setattr(settings_mod, "Settings", Fake)
    monkeypatch.setattr(settings_mod, "stored_keys", lambda path=None: frozenset(values))
    monkeypatch.setattr(doctor, "WINDOWS", windows)
    return doctor.state()[0]


def test_doctor_no_link_on_windows_is_a_public_server(monkeypatch):
    line = _first_state_line(monkeypatch, {"server.join": serverchoice.BY_LINK,
                                           "server.link": ""}, windows=True)
    assert line.status == doctor.WARN
    assert serverchoice.NO_LINK_PUBLIC in line.fix
    assert f"'{serverchoice.PUBLIC}'" in line.fix
    assert "your own private server" not in line.fix
    assert serverchoice.MY_SERVER not in line.fix


def test_doctor_no_link_on_linux_is_unchanged(monkeypatch):
    line = _first_state_line(monkeypatch, {"server.join": serverchoice.BY_LINK,
                                           "server.link": ""}, windows=False)
    assert line.status == doctor.WARN
    assert "Until then it joins your own private server" in line.fix
