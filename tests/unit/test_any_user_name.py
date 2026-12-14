"""A Windows user name with letters outside ASCII (ROADMAP 18c, CS5).

MEASURED 2026-12-14 on Windows 11 with the built app copied under
'Zoë Müller' and 'Zoë Müller-Łukasz 東京' and LOCALAPPDATA / APPDATA / TEMP
pointed there: OpenCV opened no picture (0 of 12 digit templates) and saved
none, Tesseract found no language under the second name, a path printed into
a cp1252 pipe ended the selftest in UnicodeEncodeError, and the selftest's
other checks all passed. 'Mary Ann Smith' (a space) broke nothing.
"""
import io

import numpy as np
import pytest

from hivemind import datapaths, selftest

cv2 = pytest.importorskip("cv2")

NAMES = ("Zoë Müller", "Zoë Müller-Łukasz 東京")


@pytest.mark.parametrize("name", NAMES)
def test_a_picture_is_saved_and_opened_under_such_a_name(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    image = np.arange(8 * 6 * 3, dtype=np.uint8).reshape(8, 6, 3)
    for suffix in (".png", ".jpg"):
        path = folder / f"frame{suffix}"
        assert datapaths.imwrite_any(path, image) is True
        assert path.is_file()
        back = datapaths.imread_any(path)
        assert back is not None and back.shape == image.shape
    assert np.array_equal(datapaths.imread_any(folder / "frame.png"), image)
    grey = datapaths.imread_any(folder / "frame.png", cv2.IMREAD_GRAYSCALE)
    assert grey.shape == (8, 6)


def test_a_missing_or_empty_picture_is_none_as_opencv_says_it(tmp_path):
    folder = tmp_path / NAMES[1]
    folder.mkdir()
    assert datapaths.imread_any(folder / "nothing.png") is None
    (folder / "empty.png").write_bytes(b"")
    assert datapaths.imread_any(folder / "empty.png") is None
    assert datapaths.imwrite_any(folder / "no such folder" / "x.png",
                                 np.zeros((2, 2, 3), np.uint8)) is False


def test_an_ascii_path_still_goes_to_opencvs_own_function(tmp_path):
    calls = []

    def plain_read(path, flags):
        calls.append(("read", str(path), flags))
        return "opencv's answer"

    def plain_write(path, image, params):
        calls.append(("write", str(path), params))
        return True

    assert datapaths.imread_any("C:/plain/frame.png", _plain=plain_read) == "opencv's answer"
    assert datapaths.imwrite_any("C:/plain/frame.png", None, _plain=plain_write) is True
    assert [c[0] for c in calls] == ["read", "write"]
    path = tmp_path / NAMES[0]
    path.mkdir()
    datapaths.imwrite_any(path / "a.png", np.zeros((2, 2, 3), np.uint8), _plain=plain_write)
    assert len(calls) == 2                      # the other name never reached OpenCV's


def test_the_whole_process_is_switched_once_and_can_be_switched_twice(tmp_path, monkeypatch):
    monkeypatch.setattr(cv2, "imread", cv2.imread)          # put back after the test
    monkeypatch.setattr(cv2, "imwrite", cv2.imwrite)
    assert datapaths.open_images_by_any_name() is True
    first = cv2.imread
    assert datapaths.open_images_by_any_name() is True
    assert cv2.imread is first
    folder = tmp_path / NAMES[1]
    folder.mkdir()
    assert cv2.imwrite(str(folder / "f.png"), np.full((3, 3, 3), 7, np.uint8)) is True
    assert cv2.imread(str(folder / "f.png"), cv2.IMREAD_GRAYSCALE).shape == (3, 3)
    assert cv2.imread(str(folder / "f.png")).shape == (3, 3, 3)


def test_tesseract_gets_a_folder_name_it_can_read(tmp_path):
    asked = []

    def short(text):
        asked.append(text)
        return r"C:\Users\ZOMLLE~1\tessdata"

    assert datapaths.ascii_path(r"C:\Users\Mary Ann Smith\tessdata", short=short) \
        == r"C:\Users\Mary Ann Smith\tessdata"
    assert asked == []                           # a plain name is never asked about
    assert datapaths.ascii_path(r"C:\Users\Zoë 東京\tessdata", short=short) \
        == r"C:\Users\ZOMLLE~1\tessdata"
    folder = tmp_path / NAMES[1] / "tesseract"
    (folder / "tessdata").mkdir(parents=True)
    (folder / "tesseract.exe").write_bytes(b"")
    env = {"PATH": ""}
    assert datapaths.use_bundled_tesseract(folder.parent, env) is True
    if datapaths.WINDOWS:                        # a drive without 8.3 names keeps the long one
        assert env["TESSDATA_PREFIX"].isascii() or env["TESSDATA_PREFIX"] == str(folder / "tessdata")
    else:
        assert env["TESSDATA_PREFIX"] == str(folder / "tessdata")


def test_a_path_printed_into_a_cp1252_pipe_does_not_end_the_program():
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    assert datapaths.print_any_letter([stream]) == 1
    print(r"C:\Users\Zoë Müller-Łukasz 東京\python.exe ✓", file=stream)
    stream.flush()
    assert raw.getvalue().startswith(b"C:\\Users\\Zo\xeb M\xfcller-\\u0141ukasz \\u6771\\u4eac")
    utf = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    assert datapaths.print_any_letter([utf, None]) == 0      # nothing to mend, None is skipped
    assert utf.errors == "strict"


def test_the_selftest_checks_that_pictures_open_and_save():
    assert ("picture files", selftest._images) in selftest.CHECKS
    assert selftest._images() == ""
