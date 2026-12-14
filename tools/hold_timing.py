"""How long a timed key hold REALLY lasts on this PC. Presses nothing, opens
nothing: it only sleeps and reads the clock.

A gather pattern is hundreds of holds of 0.05 to 1 s (time.sleep between key
down and key up). On a PC whose sleeps run long, every leg runs long. Run:

    python tools/hold_timing.py

and send the table. MEASURED on the Linux lead PC 2026-12-15: every row
within 0.7 ms of asked.
"""
import statistics
import sys
import time

ASKED = (0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 1.00)


def measure(asked: float, times: int, sleep=time.sleep, clock=time.perf_counter):
    over = []
    for _ in range(times):
        began = clock()
        sleep(asked)
        over.append((clock() - began - asked) * 1000.0)
    return statistics.mean(over), statistics.median(over), max(over)


def main() -> int:
    print(f"python {sys.version.split()[0]} on {sys.platform}")
    print("asked s   times   mean over ms   median over ms   worst over ms")
    for asked in ASKED:
        times = 100 if asked <= 0.2 else 20
        mean, median, worst = measure(asked, times)
        print(f"{asked:7.2f}   {times:5d}   {mean:12.2f}   {median:14.2f}   {worst:13.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
