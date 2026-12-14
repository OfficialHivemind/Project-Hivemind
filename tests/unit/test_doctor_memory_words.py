"""AD. The doctor must not end on "Everything Hivemind needs is here" at a
free-memory reading where Start refuses, on either platform, and it reads the
start's own constant (Windows, 14 Dec 2026: said at 0.5 GB free while
run_farm exits 2 below 2.0 GB)."""
import inspect
from types import SimpleNamespace

from hivemind.cli import doctor, doctor_win as dw
from hivemind.cli.doctor import FAIL, OK, WARN, Check
from hivemind.platform import memory as linux_memory
from hivemind.platform.win import memory as win_memory


def test_windows_short_reading_carries_the_key(monkeypatch):
    monkeypatch.setattr(dw, "read_memory", lambda: (0.5, 16.0, 2.0))
    check = dw.memory_check()
    assert check.status == WARN and check.key == doctor.MEMORY_SHORT
    assert check.detail == "0.5 GB free of 16 GB"


def test_enough_memory_and_an_unread_figure_do_not(monkeypatch):
    monkeypatch.setattr(dw, "read_memory", lambda: (2.1, 16.0, 2.0))
    assert dw.memory_check().status == OK and dw.memory_check().key == ""
    monkeypatch.setattr(dw, "read_memory", lambda: (0.0, 0.0, 2.0))
    assert dw.memory_check().status == WARN and dw.memory_check().key == ""


def test_linux_short_reading_carries_the_same_key(monkeypatch):
    short = SimpleNamespace(total_gb=16.0, available_gb=1.0, under_pressure=True)
    monkeypatch.setattr(linux_memory, "read", lambda: short)
    check = doctor.memory_check()
    assert check.status == FAIL and check.key == doctor.MEMORY_SHORT
    fine = SimpleNamespace(total_gb=16.0, available_gb=12.0, under_pressure=False)
    monkeypatch.setattr(linux_memory, "read", lambda: fine)
    assert doctor.memory_check().key == ""


def test_the_last_sentence_says_start_will_refuse_as_a_warning(monkeypatch):
    monkeypatch.setattr(dw, "read_memory", lambda: (0.5, 16.0, 2.0))
    text = doctor.report([Check("environment", "Roblox", OK, "found"), dw.memory_check()],
                         family="windows")
    assert "Everything Hivemind needs is here" not in text
    assert "Do not press Start yet: it will refuse, 0.5 GB free of 16 GB. Close something" in text
    assert "0 to fix" in text and "1 warnings" in text        # still a warning


def test_and_as_a_fix(monkeypatch):
    short = SimpleNamespace(total_gb=8.0, available_gb=1.2, under_pressure=True)
    monkeypatch.setattr(linux_memory, "read", lambda: short)
    text = doctor.report([doctor.memory_check()], family="arch")
    assert "Do not press Start yet: it will refuse, 1.2 GB free of 8 GB." in text
    assert "Everything Hivemind needs is here" not in text


def test_both_doctors_read_the_constant_the_start_refuses_on():
    # Windows: the doctor's `need` IS WIN_SAFE_TO_START_GB, the one check() uses
    assert "need_gb(" in inspect.getsource(dw.read_memory)
    assert "need_gb(" in inspect.getsource(win_memory.check)
    assert "WIN_SAFE_TO_START_GB" in inspect.getsource(win_memory.need_gb)
    # Linux: the doctor goes by Memory.under_pressure, which is that constant
    assert "under_pressure" in inspect.getsource(doctor.memory_check)
    assert "SAFE_TO_START_GB" in inspect.getsource(linux_memory.Memory.under_pressure.fget)
    # and no doctor writes the number down
    for fn in (dw.memory_check, doctor.memory_check, doctor.report, doctor.do_not_start):
        src = inspect.getsource(fn)
        assert "2.0" not in src and "6.0" not in src


def test_other_warnings_keep_the_old_sentence():
    text = doctor.report([Check("environment", "antivirus", WARN, "Avast is running", "a fix")],
                         family="windows")
    assert "Everything Hivemind needs is here." in text
