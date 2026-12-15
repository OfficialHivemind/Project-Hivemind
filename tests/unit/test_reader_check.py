"""tools/reader_check (ROADMAP S9 offline): its counting, on a stand-in table."""
import importlib.util
import sys
import types
from pathlib import Path

import numpy as np

import hivemind

REPO = Path(hivemind.__file__).resolve().parents[2]


def tool():
    spec = importlib.util.spec_from_file_location("reader_check", REPO / "tools" / "reader_check.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module        # dataclasses look the module up
    spec.loader.exec_module(module)
    return module


def fake_golden(tmp_path):
    import cv2
    cv2.imwrite(str(tmp_path / "a.png"), np.zeros((4, 4, 3), np.uint8))
    cv2.imwrite(str(tmp_path / "b.png"), np.full((4, 4, 3), 255, np.uint8))

    def bright(f):
        return bool(f.mean() > 100)

    def boom(f):
        raise ValueError("bad crop")
    return types.SimpleNamespace(
        FIX=tmp_path,
        READERS={"bright": bright, "fill": lambda f: 0.504, "words": lambda f: "x", "boom": boom},
        OCR={"words"}, OCR_CASES=set(),
        GOLDEN={"a.png": {"bright": False, "fill": 0.5, "words": "x", "boom": 1},
                "b.png": {"bright": False},                # wrong
                "gone.png": {"bright": True}},             # not in this checkout
        WRONG_TODAY=[("a.png", "bright", True, "dark"),    # still wrong
                     ("b.png", "fill", 0.5, "was off")])   # now right


def test_counts_pass_fail_known_wrong_and_skips(tmp_path):
    rc = tool()
    t = rc.check(fake_golden(tmp_path), ocr_ok=False)
    assert t["bright"].passed == 1 and t["bright"].tried == 3 and t["bright"].still_wrong == 1
    assert t["bright"].failed == [("b.png", False, True)]
    assert t["bright"].skipped == [("gone.png", "frame not in this checkout")]
    assert t["fill"].passed == 1 and t["fill"].now_right == ["b.png"]     # 0.504 within 0.01
    assert t["words"].skipped == [("a.png", "no tesseract")] and t["words"].tried == 0
    assert t["boom"].failed[0][2].startswith("raised ValueError")
    assert len(t["bright"].times) == 3


def test_the_report_says_failures_and_what_to_move(tmp_path):
    rc = tool()
    text = rc.report(rc.check(fake_golden(tmp_path), ocr_ok=True), ocr_ok=True)
    assert "FAIL  bright" in text and "wanted False, got True" in text
    assert "NOW RIGHT fill on b.png: move it from WRONG_TODAY into GOLDEN" in text
    assert "No checked frame at all" in text


def test_it_reads_test_golden_itself():
    golden = tool().load_golden()
    assert golden.READERS and golden.GOLDEN and set(golden.OCR) <= set(golden.READERS)
