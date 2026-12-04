"""Pure arithmetic for fabricated deadline cards. No external inputs."""
import argparse
from itertools import product

# ID, planned release, release, ready, first CPU, completion lower/upper bound.
# (None, None) means no supported bound. A missing upper bound means unbounded.
ROWS = (
    ("A", 0, 1, 2, 3, 7, 7),
    ("B", 0, 2, 2, 4, 8, 8),
    ("C", 0, 4, 4, 5, 9, 9),
    ("D", 0, 2, 3, 4, 7, 9),
    ("E", 0, 1, 2, 5, 9, None),
    ("F", 0, 1, 2, 4, None, None),
)
RELATIVE = 8


def verdict(lo, hi, deadline):
    if hi is not None and hi <= deadline:
        return "pass"
    if lo is not None and lo > deadline:
        return "miss"
    return "unknown"


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def run():
    plan = [verdict(lo, hi, p+RELATIVE) for _, p, r, y, s, lo, hi in ROWS]
    release = [verdict(lo, hi, r+RELATIVE) for _, p, r, y, s, lo, hi in ROWS]
    require(plan == ["pass", "pass", "miss", "unknown", "miss", "unknown"])
    require(release == ["pass", "pass", "pass", "pass", "unknown", "unknown"])
    stages = [(r-p, y-r, s-y, lo-s) for _, p, r, y, s, lo, hi in ROWS if lo is not None and lo == hi]
    require(stages == [(1, 1, 1, 4), (2, 0, 2, 4), (4, 0, 1, 4)])
    require(verdict(8, 8, 8) == "pass")
    require(verdict(8, None, 8) == "unknown")
    require(verdict(9, None, 8) == "miss")
    require(verdict(None, 8, 8) == "pass")
    checked = 0
    for lo, hi, due in product(range(9), repeat=3):
        if lo > hi:
            continue
        actual = {t <= due for t in range(lo, hi + 1)}
        expected = "unknown" if len(actual) == 2 else ("pass" if True in actual else "miss")
        require(verdict(lo, hi, due) == expected)
        checked += 1
    require(checked == 405)
    return "LO057 offline: 6 jobs; planned pass/miss/unknown=2/2/2; released=4/0/2; stages=3; integer interval checks=405"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
