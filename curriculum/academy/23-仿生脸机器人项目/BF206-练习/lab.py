"""BF206: fixed synthetic timings, integer roundness; Python standard library."""
import argparse
import csv
from pathlib import Path

DT = 10
TIMES = range(-120, 101, DT)
CLOSE = 0
RELEASE = 30
BASE = 10
LEVEL = 30
CASES = (
    # id, target, roundness ramp starts, vowel info becomes available, false spike
    ("long_bu", "bu", -90, -100, False),
    ("short_bu", "bu", -50, -70, False),
    ("long_bi", "bi", -90, -100, False),
    ("short_bi", "bi", -50, -70, False),
    ("late_bu", "bu", -90, -10, False),
    ("spike_bi", "bi", -90, -100, True),
)


def rows(case):
    name, target, ramp, known, spike = case
    for t in TIMES:
        active = max(ramp, known)
        roundness = BASE if target == "bi" else min(90, BASE + 10 * max(0, (t - active) // DT))
        if spike and t == -40:
            roundness = 45
        gap = 0 if CLOSE <= t < RELEASE else min(6, (CLOSE - t) // DT if t < CLOSE else 1 + (t - RELEASE) // DT)
        yield name, t, roundness, gap


def onset(trace):
    """First sample of 3 contiguous samples >= LEVEL, using only preclosure samples."""
    start = last = None
    run = 0
    for _, t, rounded, _ in trace:
        if t >= CLOSE:
            break
        if rounded < LEVEL:
            run, start, last = 0, None, t
            continue
        if run == 0 or t != last + DT:
            start, run = t, 1
        else:
            run += 1
        last = t
        if run == 3:
            return start, t
    return None


def audit():
    traces = {c[0]: tuple(rows(c)) for c in CASES}
    expected = {
        "long_bu": (-70, -50), "short_bu": (-30, -10),
        "long_bi": None, "short_bi": None, "late_bu": None, "spike_bi": None,
    }
    assert {name: onset(v) for name, v in traces.items()} == expected
    for case in CASES:
        trace = traces[case[0]]
        assert [t for _, t, _, g in trace if g == 0] == [0, 10, 20]
        assert all(r == BASE for _, t, r, _ in trace if t < case[3])
    # Drop the samples that made the original onset persistent, rather than fill them.
    assert onset(tuple(row for row in traces["long_bu"] if row[1] <= -50 and row[1] != -60)) is None
    assert onset(tuple(row for row in traces["long_bu"] if -70 <= row[1] <= -50)) == (-70, -50)
    assert onset(tuple(row for row in traces["short_bu"] if row[1] >= -20)) is None
    return traces


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, help="optional new output path; never overwrites")
    args = parser.parse_args()
    traces = audit()
    for name, trace in traces.items():
        detected = onset(trace)
        print(name, "undetected" if detected is None else
              f"onset={detected[0]} ms confirmed={detected[1]} ms lead={-detected[0]} ms")
    if args.csv is not None:
        with args.csv.open("x", encoding="utf-8", newline="") as f:
            out = csv.writer(f)
            out.writerow(("case", "relative_ms", "roundness_units", "gap_units"))
            for trace in traces.values():
                out.writerows(trace)
    print("checks passed")
