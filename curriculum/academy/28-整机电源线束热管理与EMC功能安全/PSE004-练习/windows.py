"""Finite invented paper timelines and counts; no genuine load or hardware."""
from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Stamp:
    role: str
    earliest: int
    latest: int
    width: int
    increment: int
    unit: str = "marks/tick"
    epoch: str = "paper-e1"


HORIZON = 8
BASE = (2, 3)
A = Stamp("mark-a", 0, 1, 2, 4)
B = Stamp("mark-b", 2, 3, 2, 6)


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def validate(records):
    if len({x.role for x in records}) != len(records):
        return "REPEATED_ROLE"
    for x in records:
        if x.unit != "marks/tick":
            return "UNIT_MISMATCH"
        if x.epoch != "paper-e1":
            return "EPOCH_MISMATCH"
        if not all(type(v) is int for v in (x.earliest, x.latest, x.width, x.increment)):
            return "INVALID_PAPER_RANGE"
        if not (0 <= x.earliest <= x.latest and x.width > 0 and x.increment >= 0
                and x.latest + x.width <= HORIZON):
            return "INVALID_PAPER_RANGE"
    return None


def local_envelope(records):
    lower = []
    upper = []
    for t in range(HORIZON):
        lower.append(BASE[0] + sum(x.increment for x in records
                                   if x.latest <= t < x.earliest + x.width))
        upper.append(BASE[1] + sum(x.increment for x in records
                                   if x.earliest <= t < x.latest + x.width))
    return tuple(lower), tuple(upper)


def enumerate_worlds(records, exclusive):
    outcomes = []
    choices = [range(x.earliest, x.latest+1) for x in records]
    for choices_at in product(*choices):
        activity = [tuple(i for i, (x, start) in enumerate(zip(records, choices_at, strict=True))
                          if start <= t < start + x.width) for t in range(HORIZON)]
        if exclusive and any(len(row) > 1 for row in activity):
            continue
        for base in BASE:
            timelines = tuple(base + sum(records[i].increment for i in row) for row in activity)
            outcomes.append(timelines)
    if not outcomes:
        return None
    ticks = tuple(zip(*outcomes, strict=True))
    return (tuple(min(vals) for vals in ticks), tuple(max(vals) for vals in ticks),
            (min(map(sum,outcomes)), max(map(sum,outcomes))),
            (min(map(max,outcomes)), max(map(max,outcomes))), len(outcomes))


def show(label, records, exclusive, expected, expected_area, expected_peak, expected_worlds):
    check(validate(records) is None, "malformed primary fixture")
    truth = enumerate_worlds(records, exclusive)
    check(truth is not None, "expected feasible fixture")
    lo, hi, areas, peaks, n = truth
    interval_lo, interval_hi = local_envelope(records)
    if not exclusive:
        check((lo, hi) == (interval_lo, interval_hi), label + " failure of exact local envelope")
    else:
        check(all(a <= b for a,b in zip(interval_lo, lo, strict=True))
              and all(a <= b for a,b in zip(hi, interval_hi, strict=True)),
              "interval hull must enclose constrained worlds")
    check((max(hi), areas, peaks, n) == (expected, expected_area, expected_peak, expected_worlds),
          label + " oracle expectation")
    print(f"{label}: point-upper-max={max(hi)}, independent-upper-max={max(interval_hi)}, "
          f"sum-point-upper={sum(hi)}, actual-area-range={areas}, actual-peak-range={peaks}, worlds={n}")


show("static-only", (), False, 3, (16,24), (2,3), 2)
show("two-bursts-independent", (A,B), False, 13, (36,44), (8,13), 8)
show("two-bursts-exclusive", (A,B), True, 9, (36,44), (8,9), 6)
impossible = (replace(A, latest=0, width=3), replace(B, latest=2, width=2))
check(enumerate_worlds(impossible, True) is None, "forbidden overlap must reject all worlds")
print("inconsistent-paper-constraint: NO_FEASIBLE_WORLD")
for label, records, expected in (
    ("schema-unit", (replace(A,unit="marks"),B), "UNIT_MISMATCH"),
    ("schema-epoch", (replace(A,epoch="paper-e2"),B), "EPOCH_MISMATCH"),
    ("schema-range", (replace(A,latest=8),B), "INVALID_PAPER_RANGE"),
    ("schema-repeat", (A,A), "REPEATED_ROLE"),
):
    actual = validate(records)
    check(actual == expected, label + " unexpected schema result")
    print(f"{label}: {actual}")
