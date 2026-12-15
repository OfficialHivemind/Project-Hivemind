"""ROADMAP T1: unsure reads keep their crop for labelling (telemetry/unsure),
wired to three readers, labelled by tools/label_unsure.py. Offline: no game,
no tesseract, nothing sent."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import numpy as np
import pytest

import hivemind
from hivemind.telemetry import unsure

ROOT = Path(hivemind.__file__).resolve().parents[2]


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def on(tmp_path, monkeypatch):
    """The keeper switched on into tmp_path, with a fresh rate limit."""
    monkeypatch.setattr(unsure, "ENABLED", True)
    monkeypatch.setattr(unsure, "ROOT", tmp_path / "unsure")
    monkeypatch.setattr(unsure, "_last", {})
    from hivemind.telemetry import storage
    monkeypatch.setattr(storage, "frames_allowed", lambda *a, **k: True)
    return tmp_path / "unsure"


def crop(seed: int, side: int = 24):
    return np.random.default_rng(seed).integers(0, 255, (side, side, 3), dtype=np.uint8)


# ---- the keeper ----------------------------------------------------------------

def test_the_setting_exists_and_ships_off():
    from hivemind.world import settings as schema
    entry = {e[0]: e for _, es in schema.SECTIONS for e in es}[unsure.SETTING]
    assert entry[2] == "bool" and entry[3] is False
    assert "on this PC only" in entry[4] and "labelled later" in entry[4]
    assert schema.defaults()[unsure.SETTING] is False
    assert unsure.ENABLED is False             # off until run_farm turns it on


def test_off_keeps_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(unsure, "ENABLED", False)
    monkeypatch.setattr(unsure, "ROOT", tmp_path / "unsure")
    assert unsure.keep("inventory_count", crop(1), "x8?", "a glyph") is False
    assert not (tmp_path / "unsure").exists()


def test_configure_sets_the_switch_and_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(unsure, "ENABLED", False)
    monkeypatch.setattr(unsure, "ROOT", None)
    unsure.configure(True, tmp_path / "q")
    try:
        assert unsure.ENABLED is True and unsure.root() == tmp_path / "q"
    finally:
        unsure.configure(False)
    assert unsure.ENABLED is False


def test_on_keeps_the_crop_and_a_line(on):
    c = crop(1)
    assert unsure.keep("Inventory Count", c, "x8?", "a glyph was unsure",
                       box=(25, 135, 70, 45), frame_shape=(922, 306, 3),
                       now=lambda: 1234.5)
    folder = on / "inventory_count"
    rows = [json.loads(line) for line in (folder / "queue.jsonl").read_text().splitlines()]
    assert len(rows) == 1
    row = rows[0]
    assert row["reader"] == "inventory_count" and row["guess"] == "x8?"
    assert row["why"] == "a glyph was unsure" and row["time"] == 1234.5
    assert row["box"] == [25, 135, 70, 45] and row["frame_shape"] == [922, 306, 3]
    import cv2
    back = cv2.imread(str(folder / row["file"]))
    assert back.shape == c.shape and (back == c).all()     # the crop, not a frame


def test_a_reader_is_rate_limited(on):
    clock = Clock()
    assert unsure.keep("hud_honey", crop(1), clock=clock)
    clock.t += unsure.MIN_GAP_S - 1
    assert not unsure.keep("hud_honey", crop(2), clock=clock)
    assert unsure.keep("hud_pollen", crop(3), clock=clock)     # its own limit
    clock.t += 2
    assert unsure.keep("hud_honey", crop(4), clock=clock)
    assert len(unsure.entries(on, "hud_honey")) == 2


def test_the_same_crop_is_kept_once(on):
    clock = Clock()
    assert unsure.keep("inventory_name", crop(7), clock=clock)
    clock.t += 100
    assert not unsure.keep("inventory_name", crop(7), clock=clock)
    assert len(unsure.entries(on)) == 1


def test_the_count_cap_drops_the_oldest(on, monkeypatch):
    monkeypatch.setattr(unsure, "MAX_PER_READER", 3)
    clock = Clock()
    for i in range(5):
        clock.t += 60
        assert unsure.keep("inventory_count", crop(i), str(i), now=lambda i=i: 100.0 + i,
                           clock=clock)
    left = unsure.entries(on, "inventory_count")
    assert [r["guess"] for r in left] == ["2", "3", "4"]
    assert len(list((on / "inventory_count").glob("*.png"))) == 3


def test_the_disk_cap_drops_the_oldest_of_any_reader(on, monkeypatch):
    clock = Clock()
    for i, reader in enumerate(["hud_honey", "inventory_name", "hud_pollen"]):
        clock.t += 60
        unsure.keep(reader, crop(i, 64), reader, now=lambda i=i: 100.0 + i, clock=clock)
    size = sum(p.stat().st_size for p in on.rglob("*") if p.is_file())
    monkeypatch.setattr(unsure, "MAX_BYTES", size)           # full to the byte
    clock.t += 60
    assert unsure.keep("bee_menu_count", crop(9, 64), "new", now=lambda: 200.0, clock=clock)
    readers = [r["reader"] for r in unsure.entries(on)]
    assert "hud_honey" not in readers and "bee_menu_count" in readers
    assert sum(p.stat().st_size for p in on.rglob("*") if p.is_file()) <= size


def test_it_never_raises(on, monkeypatch, tmp_path):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder")
    monkeypatch.setattr(unsure, "ROOT", blocker)               # unwritable
    assert unsure.keep("hud_honey", crop(1)) is False
    monkeypatch.setattr(unsure, "ROOT", on)
    assert unsure.keep("hud_honey", None) is False
    assert unsure.keep("hud_honey", "not an image") is False
    assert unsure.keep("hud_honey", np.zeros((0, 0, 3), np.uint8)) is False


def test_the_low_disk_guard_is_asked(on, monkeypatch):
    from hivemind.telemetry import storage
    monkeypatch.setattr(storage, "frames_allowed", lambda *a, **k: False)
    assert unsure.keep("hud_honey", crop(1)) is False


# ---- the readers -------------------------------------------------------------

@pytest.fixture
def calls(monkeypatch):
    got = []
    monkeypatch.setattr(unsure, "ENABLED", True)
    monkeypatch.setattr(unsure, "keep", lambda reader, c, guess="", why="", **kw:
                        got.append((reader, c.shape, guess, why, kw)) or True)
    return got


def test_inventory_rows_keep_their_band_only_when_unsure(monkeypatch, calls):
    from hivemind.act import inventory_look as look
    page = np.zeros((400, 306, 3), np.uint8)
    rows = [look.Row(top=100, read="Ticket", name="Ticket", key="ticket", text="x83", count=83),
            look.Row(top=190, read="Zzqx", why=""),
            look.Row(top=280, read="Gumdrops", name="Gumdrops", key="gumdrops",
                     text="x1?6", why="a glyph was unsure (lowest 0.41)"),
            look.Row(top=10, read="Stinger", name="Stinger", key="stinger",
                     why="no count drawn")]
    monkeypatch.setattr(look, "read_page", lambda *a, **k: rows)
    got = look.read_pages([page], known={"ticket": "Ticket"}, templates=object(),
                          run=lambda *a, **k: None)
    assert got.counts == {"ticket": 83} and len(got.unsure) == 2
    assert [(c[0], c[2]) for c in calls] == [("inventory_name", "Zzqx"),
                                             ("inventory_count", "x1?6")]
    x0, dy0, x1, dy1 = look.NAME_BAND
    assert calls[0][1] == (dy1 - dy0, x1 - x0, 3)              # the band, not the page
    assert calls[0][4]["box"] == (x0, 190 + dy0, x1 - x0, dy1 - dy0)
    cx0, cdy0, cx1, cdy1 = look.COUNT_BAND
    assert calls[1][1] == (cdy1 - cdy0, cx1 - cx0, 3)
    assert calls[1][3] == "a glyph was unsure (lowest 0.41)"


def test_inventory_keeps_nothing_while_off(monkeypatch):
    from hivemind.act import inventory_look as look
    monkeypatch.setattr(unsure, "ENABLED", False)
    hit = []
    monkeypatch.setattr(unsure, "keep", lambda *a, **k: hit.append(a))
    page = np.zeros((400, 306, 3), np.uint8)
    assert look.keep_unsure(page, look.Row(top=190, read="?"), "name") is False
    assert hit == []


class _Templates:
    chars = "0123456789"


def _hud(monkeypatch, text):
    from hivemind.brain import farm
    monkeypatch.setattr(farm.ss, "hud_present", lambda *a, **k: True)
    monkeypatch.setattr(farm.ss, "hud_region", lambda frame, region: (10, 20, 30, 12))
    monkeypatch.setattr(farm.ss, "pollen_bar_fill", lambda frame: 0.5)
    monkeypatch.setattr(farm.digits, "read", lambda roi, t: (text, 0.42))
    frame = np.random.default_rng(3).integers(0, 255, (1080, 1920, 3), dtype=np.uint8)
    return farm.HudReader(lambda: frame, _Templates()), frame


def test_an_unreadable_hud_counter_keeps_its_pill(monkeypatch, calls):
    hud, frame = _hud(monkeypatch, "12,3?4")
    r = hud.honey()
    assert r.state.name == "UNREADABLE"
    assert len(calls) == 1
    reader, shape, guess, why, kw = calls[0]
    assert reader == "hud_honey" and shape == (12, 30, 3) and guess == "12,3?4"
    assert "did not parse" in why and kw["box"] == (10, 20, 30, 12)
    assert tuple(kw["frame_shape"]) == frame.shape


def test_a_good_hud_read_keeps_nothing(monkeypatch, calls):
    hud, _frame = _hud(monkeypatch, "123,456")
    assert hud.honey().value == 123456
    assert calls == []


def test_a_bee_row_whose_reads_disagree_keeps_its_row(monkeypatch, calls):
    from hivemind.act import beemenu
    bm = beemenu.bm
    rows = {"a": np.full((40, 280, 3), 10, np.uint8), "b": np.full((40, 280, 3), 20, np.uint8)}
    monkeypatch.setattr(bm, "row_crops", lambda image: [(0, rows["a"]), (50, rows["b"])])
    monkeypatch.setattr(bm, "gifted_star", lambda row: False)
    monkeypatch.setattr(bm, "match_name", lambda text: text)
    answers = {("a", bm.ROW_COUNT_QUESTION): "3", ("a", bm.ROW_COUNT_AGAIN): "3",
               ("b", bm.ROW_COUNT_QUESTION): "1", ("b", bm.ROW_COUNT_AGAIN): "2"}

    def ask(image, question):
        key = "a" if image is rows["a"] else "b" if image is rows["b"] else None
        if question == bm.ROW_NAME_QUESTION:
            return key
        return answers.get((key, question))

    monkeypatch.setattr(beemenu.inventory.inv, "answer_count",
                        lambda text: int(text) if text else None)
    result = beemenu.BeeRead()
    page = np.zeros((300, 306, 3), np.uint8)
    beemenu.count_bees([(page, "")], ask, lambda t: None, result, ocr=lambda i: (None, None))
    assert result.unsure.get("b") == ["1", "2"]
    assert [(c[0], c[2]) for c in calls] == [("bee_menu_count", "b: 1 / 2")]
    assert calls[0][1] == rows["b"].shape


# ---- privacy -----------------------------------------------------------------

def test_no_private_reader_calls_the_keeper():
    """Chat, leaderboard, player list, name tags and token crops round the
    world never keep anything: only the three readers above do."""
    callers = set()
    for path in (ROOT / "src" / "hivemind").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if "unsure.keep(" in text and path.name != "unsure.py":
            callers.add(path.relative_to(ROOT / "src" / "hivemind").as_posix())
    assert callers == {"act/inventory_look.py", "brain/farm.py", "act/beemenu.py"}


def test_run_farm_reads_the_setting():
    text = (ROOT / "scripts" / "run_farm.py").read_text(encoding="utf-8")
    assert "unsure_reads.configure(bool(settings.bool(unsure_reads.SETTING))" in text


# ---- the labeller ------------------------------------------------------------

def _tool():
    spec = importlib.util.spec_from_file_location("label_unsure", ROOT / "tools/label_unsure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_labeller_lists_labels_and_skips(on, tmp_path, capsys):
    tool = _tool()
    clock = Clock()
    for i, reader in enumerate(["inventory_count", "inventory_count", "hud_honey"]):
        clock.t += 60
        unsure.keep(reader, crop(i), f"g{i}", f"w{i}", box=(1, 2, 3, 4),
                    now=lambda i=i: 100.0 + i, clock=clock)
    ids = [r["id"] for r in unsure.entries(on)]
    out = tmp_path / "fixtures"

    assert tool.main(["--queue", str(on), "--list"]) == 0
    listed = capsys.readouterr().out
    assert "3 crops to label" in listed and all(i in listed for i in ids)

    assert tool.main(["--queue", str(on), "--out", str(out), "--label", ids[0], "x83"]) == 0
    labels = json.loads((out / "inventory_count" / "labels.json").read_text(encoding="utf-8"))
    item = labels["items"][f"{ids[0]}.png"]
    assert item == {"truth": "x83", "guess": "g0", "why": "w0", "box": [1, 2, 3, 4],
                    "kept_at": 100.0}
    assert "_note" in labels and (out / "inventory_count" / f"{ids[0]}.png").is_file()

    assert tool.main(["--queue", str(on), "--skip", f"hud_honey/{ids[2]}"]) == 0
    left = [r["id"] for r in unsure.entries(on)]
    assert left == [ids[1]]
    assert not (on / "hud_honey" / f"{ids[2]}.png").exists()
    assert not (out / "hud_honey").exists()                   # skipped, not labelled

    assert tool.main(["--queue", str(on), "--out", str(out), "--label", ids[1], "x7"]) == 0
    labels = json.loads((out / "inventory_count" / "labels.json").read_text(encoding="utf-8"))
    assert set(labels["items"]) == {f"{ids[0]}.png", f"{ids[1]}.png"}
    assert unsure.entries(on) == []

    assert tool.main(["--queue", str(on), "--skip", "nosuchid"]) == 1


def test_var_is_not_committed():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert any(line.strip().rstrip("/") in ("var", "/var") for line in ignore.splitlines())
