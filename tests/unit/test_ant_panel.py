import sys
from pathlib import Path

import hivemind

sys.path.insert(0, str(Path(hivemind.__file__).resolve().parents[2] / "scripts"))
import run_farm  # noqa: E402


def test_ant_pass_panel_takes_a_misread_last_word():
    ok = run_farm.is_ant_pass_panel
    assert ok("Spend 1 Ant Pass to Play the Ant Challenge")
    assert ok("Spend 1 Ant Pass to Play the Ant Challendge")   # 13 Dec read
    assert ok("spend 1 ant pass  to play the ant challange")


def test_ant_pass_panel_refuses_other_costs_and_places():
    ok = run_farm.is_ant_pass_panel
    assert not ok("Spend 1 Ticket to Play the Ant Challenge")
    assert not ok("Spend 50,000 Honey to Play the Ant Challenge")
    assert not ok("Spend 1 Ant Pass to Play the Ant Challenge Again Now")
    assert not ok("Use the Free Ant Pass Dispenser")
    assert not ok("")
    assert not ok(None)
