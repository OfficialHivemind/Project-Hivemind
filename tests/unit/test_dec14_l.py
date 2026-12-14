"""BB: with no link on Windows, target()'s line and Start's say one thing."""
import pathlib

import hivemind
from hivemind.act import bootstrap
from hivemind.platform import lastserver
from hivemind.platform.lastserver import BY_LINK, BY_NAME, FOLLOW_ME, MY_SERVER, PUBLIC

REPO = pathlib.Path(hivemind.__file__).resolve().parents[2]
LINK = "https://www.roblox.com/share?code=0123456789abcdef0123456789abcdef&type=Server"
NEVER = lambda server: False          # noqa: E731
ALWAYS = lambda server: True          # noqa: E731


def test_no_windows_line_promises_a_private_server_it_cannot_join():
    for join in (BY_LINK, BY_NAME, FOLLOW_ME):
        t = lastserver.target(join, "", failed=NEVER, last=lambda: None, windows=True)
        assert t.server is None and "your own private server" not in t.said, t.said
        assert PUBLIC in t.said, t.said
    said = lastserver.target(BY_LINK, "", windows=True).said
    assert said.endswith(f"{PUBLIC} instead") and PUBLIC in bootstrap.WINDOWS_PUBLIC


def test_a_failed_link_on_windows_names_no_fallback_because_start_stops():
    t = lastserver.target(BY_LINK, LINK, failed=ALWAYS, windows=True)
    assert t.link_failed and t.server is None
    assert "instead" not in t.said and PUBLIC not in t.said
    assert "0123456789abcdef" not in t.said
    farm = (REPO / "scripts" / "run_farm.py").read_text(encoding="utf-8")
    assert "if link_failed and current_platform.WINDOWS and not kept:" in farm


def test_linux_says_what_it_said():
    own = "your own private server"
    assert lastserver.target(BY_LINK, "", windows=False).said.endswith(f"{own} instead")
    failed = lastserver.target(BY_LINK, LINK, failed=ALWAYS, windows=False)
    assert failed.link_failed and f"{own} instead (save a new link" in failed.said
    assert lastserver.target(MY_SERVER, "", windows=False).said == f"joining {own}"


def test_the_default_with_no_link_on_windows_says_a_public_server():
    # run_farm prints `said` unless it is exactly Linux's plain line, so on
    # Windows this is now printed, just above bootstrap.WINDOWS_PUBLIC
    assert lastserver.target(MY_SERVER, "", windows=True).said == f"joining {PUBLIC}"
    farm = (REPO / "scripts" / "run_farm.py").read_text(encoding="utf-8")
    assert 'chosen.said != "joining your own private server"' in farm
