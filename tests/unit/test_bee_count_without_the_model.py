"""The bee count is read from the menu's header with no vision model
(act/beemenu.count_bees header_only, ROADMAP 18c CP2)."""
import numpy as np

from hivemind.act import beemenu

PAGE = (np.zeros((400, 300, 3), np.uint8), "")


def _never(*_a, **_k):
    raise AssertionError("the model was asked")


def _count(pages, header):
    result = beemenu.BeeRead(ok=True, pages=len(pages), header_only=True)
    reads = iter(header)
    beemenu.count_bees(pages, _never, lambda _t: None, result,
                       ocr=lambda _image: next(reads), header_only=True)
    return result


def test_two_pages_that_agree_give_the_count_and_ask_nothing():
    got = _count([PAGE, PAGE], [(43, 36), (43, 36)])
    assert got.total == 43 and got.counts == {} and got.rejected == {}


def test_one_page_stands_when_both_header_numbers_read_and_a_hive_can_hold_it():
    assert _count([PAGE], [(7, 5)]).total == 7


def test_one_page_does_not_stand_on_half_a_header_or_an_impossible_hive():
    assert _count([PAGE], [(7, None)]).total is None
    assert _count([PAGE], [(430, 36)]).total is None
    assert _count([PAGE], [(None, None)]).total is None


def test_pages_that_disagree_do_not_stand_past_the_first_ones_own_check():
    assert _count([PAGE, PAGE], [(43, 36), (48, 36)]).total == 43   # the first page's read, in range
    assert _count([PAGE, PAGE], [(430, 36), (48, 36)]).total is None


def test_the_gates_read_that_count(tmp_path):
    got = _count([PAGE, PAGE], [(12, 9), (12, 9)])
    beemenu.write(tmp_path / "bees.json", got)
    assert beemenu.count_for_gates(tmp_path / "bees.json") == 12


def test_the_stand_in_answers_a_page_with_its_header_and_a_row_with_nothing():
    from hivemind.vision import beemenu as bm
    said = beemenu.header_ask(PAGE[0], bm.TRANSCRIBE, ocr=lambda _i: (43, 36))
    assert bm.header(said) == (43, 36) and bm.looks_like_bee_list(said)
    assert beemenu.header_ask(PAGE[0], bm.TRANSCRIBE, ocr=lambda _i: (None, None)) == ""
    assert not bm.looks_like_bee_list("")
    assert beemenu.header_ask(PAGE[0], bm.ROW_NAME_QUESTION, ocr=lambda _i: (43, 36)) is None
