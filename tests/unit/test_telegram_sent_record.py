"""Every alert is written down with whether it went (scripts/telegram_alerts
note_sent)."""
import json
import sys
from pathlib import Path

import hivemind

sys.path.insert(0, str(Path(hivemind.__file__).resolve().parents[2] / "scripts"))
import telegram_alerts as tg  # noqa: E402


def test_a_sent_and_an_unsent_line_are_both_recorded(tmp_path):
    path = tmp_path / "sent.jsonl"
    tg.note_sent("💸 Bought: Hive Slot for 9.29B Honey.", True, path=path)
    tg.note_sent("Stopped.", False, "URLError, kept in the outbox", path=path)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["sent"] for r in rows] == [True, False]
    assert rows[0]["text"].startswith("💸 Bought: Hive Slot") and rows[1]["why"].startswith("URLError")


def test_a_record_that_cannot_be_written_is_not_an_error(tmp_path):
    tg.note_sent("x", True, path=tmp_path / "no" / "such" / "folder" / "sent.jsonl")


def test_send_records_both_outcomes(tmp_path, monkeypatch):
    path = tmp_path / "sent.jsonl"
    monkeypatch.setattr(tg, "var", lambda name: path)
    monkeypatch.setattr(tg, "env", lambda: {"TELEGRAM_CHAT": "1"})
    monkeypatch.setattr(tg, "api", lambda *a, **k: None)
    tg.send("one")

    def down(*a, **k):
        raise OSError("no network")
    monkeypatch.setattr(tg, "api", down)
    monkeypatch.setattr(tg, "offline", lambda exc: False)
    tg.send("two")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [(r["text"], r["sent"]) for r in rows] == [("one", True), ("two", False)]
