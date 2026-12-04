"""Full synthetic capstone, using only fabricated in-memory records."""
import argparse
from itertools import product

# key, actual release, ready, run, encoded rates, finish range, sibling overlap
CASES = (
    ("baseline", 1, 2, 3, (2,2,2,2), (7,7), 0),
    ("release", 3, 4, 5, (2,2,2,2), (9,9), 0),
    ("queue", 1, 2, 5, (2,2,2,2), (9,9), 0),
    ("share", 1, 2, 3, (1,1,1,1,2,2), (9,9), 4),
    ("unknown", 1, 2, 3, None, (7,9), None),
)
DUE = 8
WORK = 8


def require(condition):
    if not condition:
        raise RuntimeError("synthetic replay mismatch")


def verdict(low, high, due):
    if high <= due:
        return "pass"
    if low > due:
        return "miss"
    return "unknown"


def first_completion(rates, work):
    done = 0
    for t, rate in enumerate(rates, 1):
        done += rate
        if done >= work:
            return t
    return None


def row(card):
    name, release, ready, first, rates, (low, high), siblings = card
    require(0 <= release <= ready <= first <= low <= high)
    if rates is None:
        require(siblings is None and low != high)
        after = (low-first, high-first)
    else:
        after = first_completion(rates, WORK)
        require(after == len(rates) and low == high == first+after)
        require(siblings == rates.count(1))
    return name, (release, ready-release, first-ready, after), verdict(low, high, DUE)


def run():
    expected = (
        ("baseline", (1,1,1,4), "pass"),
        ("release", (3,1,1,4), "miss"),
        ("queue", (1,1,3,4), "miss"),
        ("share", (1,1,1,6), "miss"),
        ("unknown", (1,1,1,(4,6)), "unknown"),
    )
    require(tuple(map(row, CASES)) == expected)
    require(sum(expected[0][1]) == 7)
    require(tuple(sum(e[1]) for e in expected[1:4]) == (9,9,9))
    count = 0
    for rates in product(range(3), repeat=5):
        individual_units = [step for step, rate in enumerate(rates, 1) for _ in range(rate)]
        for work in range(1, 12):
            expected_end = individual_units[work-1] if len(individual_units) >= work else None
            require(first_completion(rates, work) == expected_end)
            count += 1
    interval_count = 0
    for low, high, due in product(range(7), repeat=3):
        if low > high:
            continue
        worlds = {t <= due for t in range(low, high+1)}
        expected_verdict = "unknown" if len(worlds) == 2 else ("pass" if True in worlds else "miss")
        require(verdict(low, high, due) == expected_verdict)
        interval_count += 1
    require(count == 2673 and interval_count == 196)
    return "LO060 offline: finishes=7/9/9/9/[7,9]; verdict=1pass/3miss/1unknown; equal late signatures=release/queue/share; work-grid=2673 deadline-grid=196"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
