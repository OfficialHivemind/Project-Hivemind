"""The purchase alert states the price the bot was charged (run 1320,
2026-12-14 15:21: the panel's words read "9.Z29B")."""
import importlib.util
from pathlib import Path

import hivemind

ROOT = Path(hivemind.__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("tg_price", ROOT / "scripts/telegram_alerts.py")
tg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tg)

ASKED = "    15:21:07  buying at the Mountain Top Shop: the Hive Slot for 9,296,140,310 honey"
BOUGHT = ("    15:21:43  buying at the Mountain Top Shop: bought it — "
          "'Hive Slot | 9.Z29B Honey | Buy for 9.29B Honey'")


def _on(tmp_path):
    path = tmp_path / "settings.yaml"
    path.write_text("telegram.alerts: true\ntelegram.purchases: true\n")
    return path


def test_the_exact_price_is_in_the_alert(tmp_path):
    seen: dict = {}
    on = _on(tmp_path)
    assert tg.triage(ASKED, seen, 0.0, settings=on) is None
    assert tg.triage(BOUGHT, seen, 1.0, settings=on)[2] == \
        "💸 Bought: Hive Slot for 9,296,140,310 honey."


def test_without_the_price_line_the_panel_words_stand(tmp_path):
    on = _on(tmp_path)
    assert "9.Z29B" in tg.triage(BOUGHT, {}, 0.0, settings=on)[2]
