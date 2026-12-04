"""Invented timings only; no OS observation or external input."""
import argparse
from itertools import product

# Identity, attempt, accepted ready, first run, proof of continuous ready before cut.
ROWS = (
    ("A", 1, 4, 9, True),
    ("B", 3, 4, 12, True),
    ("C", 5, 6, None, True),
    ("D", 8, None, 15, False),
    ("E", 7, 10, 14, True),
    ("F", 9, 11, None, False),
)
CUT = 16


def classify(row, cut):
    ident, attempt, ready, run, continuous = row
    if ready is None:
        return ident, "unknown_start", None, None
    if not attempt <= ready < cut:
        raise ValueError("start outside contract")
    if run is None or run >= cut:
        return ident, ("censored" if continuous else "unknown_end"), ready-attempt, (cut-ready if continuous else None)
    if run < ready or not continuous:
        raise ValueError("invalid episode")
    return ident, "paired", ready-attempt, run-ready


def require(cond):
    if not cond:
        raise RuntimeError("synthetic check failed")


def run():
    results = [classify(r, CUT) for r in ROWS]
    require(results == [
        ("A", "paired", 3, 5), ("B", "paired", 1, 8),
        ("C", "censored", 1, 10), ("D", "unknown_start", None, None),
        ("E", "paired", 3, 4), ("F", "unknown_end", 2, None),
    ])
    require(classify(("x", 1, 2, 16, True), 16)[1:] == ("censored", 1, 14))
    require(classify(("x", 1, 2, 2, True), 16)[1:] == ("paired", 1, 0))
    paired = [r for r in results if r[1] == "paired"]
    require(sum(r[2] for r in paired) == 7)
    require(sum(r[3] for r in paired) == 17)
    require(sum(r[2] + r[3] for r in paired) == 24)
    require([r[0] for r in paired if r[3] >= 7] == ["B"])
    require([r[0] for r in paired if r[2] + r[3] >= 7] == ["A", "B", "E"])
    count = 0
    for before, wait, headroom in product(range(5), range(7), range(1, 8)):
        ready = 2 + before
        cut = ready + headroom
        v = classify(("x", 2, ready, ready+wait, True), cut)
        occupied = sum(ready <= t < ready+wait for t in range(ready, cut))
        require(v[2:] == (before, occupied))
        require((v[1] == "paired") == (wait < headroom))
        count += 1
    require(count == 245)
    return "LO056 offline: 6 rows; paired=3; censored=1(10); unknown_start=1; unknown_end=1; before=7 ready=17 combined=24; threshold7=1/3 vs 3/3; grid=245"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    print(run())
