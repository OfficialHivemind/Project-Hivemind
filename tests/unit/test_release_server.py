"""The release-gap "server + setup check" package: a public server choice,
stops that say what to do, and `hivemind check-game`."""
import types

import numpy as np

from hivemind.act import checkgame, hive
from hivemind.platform import lastserver, memory


def test_a_public_server_is_a_choice_and_joins_public():
    t = lastserver.target(lastserver.PUBLIC)
    assert t.public and t.server is None and lastserver.PUBLIC in lastserver.JOIN_CHOICES
    assert not lastserver.target(lastserver.MY_SERVER).public        # the default is unchanged


def test_the_drawer_with_no_private_join_says_where_the_choice_is():
    from hivemind.act import join
    import inspect
    assert "NO_PRIVATE_SERVER" in inspect.getsource(join.join_private_server)
    assert lastserver.PUBLIC in lastserver.NO_PRIVATE_SERVER
    assert lastserver.NO_PRIVATE_SERVER.startswith("if you have no")   # it also fails with one


def test_a_failed_share_link_is_marked_so_windows_can_stop():
    link = "https://www.roblox.com/share?code=abcdef0123456789abcdef0123456789&type=Server"
    assert lastserver.share_link(link) is not None
    again = lastserver.target(lastserver.BY_LINK, link, failed=lambda s: True)
    assert again.link_failed and again.server is None
    assert not lastserver.target(lastserver.BY_LINK, link, failed=lambda s: False).link_failed
    assert "copy a new one" in lastserver.LINK_DID_NOT_JOIN


def test_claim_misses_in_a_row_reach_the_stop():
    rows = [{"at": 100.0 + i, "ok": False} for i in range(hive.CLAIM_STOP_MISSES)]
    assert hive.misses_in_a_row(rows, 110.0, 3600) >= hive.CLAIM_STOP_MISSES
    assert hive.misses_in_a_row([{"at": 99.0, "ok": True}] + rows[:2], 110.0, 3600) \
        < hive.CLAIM_STOP_MISSES
    assert "private server" in hive.NO_FREE_HIVE
    # only a join that was not their own private server stops; the streak ends there
    assert hive.claim_stops(3, own_server=False) and not hive.claim_stops(2, own_server=False)
    assert not hive.claim_stops(12, own_server=True)
    import pathlib
    import hivemind
    src = (pathlib.Path(hivemind.__file__).resolve().parents[2] / "scripts" / "run_farm.py"
           ).read_text(encoding="utf-8")
    stop = src[src.index("if hive_mod.claim_stops(misses, own_server):"):]
    assert stop.index("CLAIM_HISTORY_FILE.unlink(missing_ok=True)") < stop.index("return GAME_GUARD_EXIT")


def test_the_memory_refusal_says_what_helps():
    state = memory.Memory(total_gb=8.0, available_gb=2.0, swap_total_gb=4.0, swap_used_gb=0.0)
    advice = state.advice()
    assert "close other programs" in advice and "perf.vlm" in advice


class _Input:
    def __init__(self):
        self.held_keys, self.released = set(), 0

    def release_all(self):
        self.released += 1

    def focus_game(self):
        self.focused = getattr(self, "focused", 0) + 1


def _ready(ok=True, shape=(1080, 1920, 4)):
    closed = []
    return types.SimpleNamespace(
        ok=ok, reason="in game" if ok else "the game never opened a window", seconds=1.0,
        input=_Input(), capture=types.SimpleNamespace(capture=lambda: np.zeros(shape, np.uint8)),
        close=lambda: closed.append(1), closed=closed)


def _run(ready, moved, monkeypatch, tmp_path, lock=lambda path: object()):
    monkeypatch.setattr(checkgame, "var", lambda *parts: tmp_path.joinpath(*parts))
    (tmp_path / "night").mkdir(exist_ok=True)
    said, bundles, calls = [], [], []

    def start(**args):
        calls.append(args)
        return ready
    code = checkgame.run(start=start, say=said.append, bundle=lambda: bundles.append(1),
                         moved=moved, settings={"server.join": lastserver.PUBLIC},
                         lock=lock, blocked=lambda s: "")
    return code, said, bundles, calls


def test_check_game_fails_in_plain_words_and_always_closes(monkeypatch, tmp_path):
    ready = _ready()          # a black picture: the right size, nothing readable
    code, said, bundles, calls = _run(ready, lambda i, c, k: 0.0, monkeypatch, tmp_path)
    text = "\n".join(said)
    assert code == 1 and bundles == [1] and ready.closed == [1]
    assert calls == [{"private": False, "server": None, "row_name": ""}]   # the public choice
    assert "PASS  Join the game" in text and "PASS  Game picture size: 1920x1080" in text
    assert "FAIL  Read Honey" in text
    assert "FAIL  Game screen layout: frame 1920x1080" in text
    assert "FAIL  Menu buttons in place: quests 0.00" in text
    assert "FAIL  Keys move the character: W moved the picture 0 px, S moved" in text
    assert "PASS  All keys released" in text and ready.input.released >= 1
    assert (tmp_path / "night" / "check-game.log").read_text().startswith("PASS  Join")


def test_check_game_w_alone_passes_and_s_is_not_pressed(monkeypatch, tmp_path):
    pressed = []
    _, said, _, _ = _run(_ready(), lambda i, c, k: pressed.append(k) or 90.0,
                         monkeypatch, tmp_path)
    assert pressed == ["w"] and any(s.startswith("PASS  Keys move") for s in said)


def test_check_game_moves_the_pointer_again_before_its_keys(monkeypatch, tmp_path):
    """2026-12-09, three live joins: the keys did nothing until one more pointer move in the world."""
    ready, order = _ready(), []
    ready.input.focus_game = lambda: order.append("pointer")
    _run(ready, lambda i, c, k: order.append(k) or 90.0, monkeypatch, tmp_path)
    assert order == ["pointer", "w"]
    # ...and a world that is not listening yet gets the pointer again, not a verdict
    ready, order = _ready(), []
    ready.input.focus_game = lambda: order.append("pointer")
    flows = iter([0.0, 0.0, 0.0, 15.0])
    _, said, _, _ = _run(ready, lambda i, c, k: order.append(k) or next(flows), monkeypatch, tmp_path)
    assert order == ["pointer", "w", "s", "pointer", "w", "s"]
    assert any(line.startswith("PASS  Keys move the character") for line in said)


def test_check_game_never_starts_beside_a_bot_or_goes_on_after_a_failed_join(monkeypatch, tmp_path):
    code, said, _, calls = _run(_ready(), None, monkeypatch, tmp_path, lock=lambda path: None)
    assert code == 1 and calls == [] and checkgame.STOP_FIRST in said[0]
    bad = _ready(ok=False)
    code, said, _, _ = _run(bad, None, monkeypatch, tmp_path)
    assert code == 1 and said[0].startswith("FAIL  Join the game") and bad.closed == [1]
    assert not any("Game picture" in s for s in said)


def test_check_game_on_windows_does_not_join_public_after_a_failed_link(monkeypatch, tmp_path):
    from hivemind.platform import current
    record = tmp_path / "last_server.json"
    record.write_text("{}")
    monkeypatch.setattr(current, "WINDOWS", True)
    monkeypatch.setattr(lastserver, "RECORD", record)
    monkeypatch.setattr(lastserver, "target", lambda *a, **k: lastserver.Target(
        None, "", "", link_failed=True))
    code, said, _, calls = _run(_ready(), None, monkeypatch, tmp_path)
    assert code == 1 and calls == [] and not record.exists()
    assert said[0].startswith(f"FAIL  Join the game: {lastserver.LINK_DID_NOT_JOIN}")


def test_the_command_and_both_buttons_exist():
    from hivemind.cli import main
    assert "check-game" in main.COMMANDS
    from hivemind.gui.panels.status import CHECK_TEXT
    assert CHECK_TEXT == "Test my setup"


def test_the_window_shows_the_checks_own_lines_only(tmp_path):
    from hivemind.gui.window import check_game_lines
    seen = {}

    def popen(argv, **kw):
        seen["argv"], seen["env"] = argv, kw["env"]
        return types.SimpleNamespace(
            stdout=iter(["  sober: pid 1\n", "PASS  Join the game: in game in 40s\n", "\n"]),
            wait=lambda: 0)
    said = []
    check_game_lines(tmp_path, said.append, popen=popen)
    assert said == ["PASS  Join the game: in game in 40s"]
    assert seen["argv"][1:] == ["-m", "hivemind.cli.main", "check-game"]
    assert seen["env"]["PYTHONPATH"].startswith(str(tmp_path / "src"))


def test_travel_is_the_held_second_over_the_still_one_and_always_lets_the_key_go(monkeypatch):
    """Measured 2026-12-10: no key 0.0 px; a held second 8-95 px depending on the view."""
    from hivemind.vision import flow as flow_mod
    down = []
    step = lambda px: np.array([[[10.0, 10.0], [10.0, 10.0 + px]], [[900.0, 600.0], [900.0, 650.0]]])  # the second is on the character
    monkeypatch.setattr(flow_mod, "FlowTracker", lambda: types.SimpleNamespace(
        update=lambda frame: types.SimpleNamespace(pairs=step(0.5 if down else 0.1))))
    monkeypatch.setattr(checkgame.time, "sleep", lambda s: None)
    ticks = iter(range(1000))
    inp = types.SimpleNamespace(press=lambda k: down.append(k), release=lambda k: down.clear())
    cap = types.SimpleNamespace(capture=lambda: None)
    moved = checkgame.travel(inp, cap, "s", hold=20, clock=lambda: next(ticks))
    assert 6.0 < moved < 9.0 and moved > checkgame.MOVED_PX      # about 19 x 0.5 less 2 x 9 x 0.1
    assert down == []
    monkeypatch.setattr(flow_mod, "FlowTracker", lambda: types.SimpleNamespace(
        update=lambda frame: types.SimpleNamespace(pairs=step(0.1))))        # a game that does not react
    assert checkgame.travel(inp, cap, "s", hold=20, clock=lambda: next(ticks)) < checkgame.MOVED_PX
