from collections import Counter
from fractions import Fraction
from itertools import product

BLUE = ("studio", "blue.1", "in", "edge")
OTHER = ("annex", "blue.1", "in", "edge")
WHITE = ("studio", "white.1", "out", "edge")
PLAN = dict(zip("ABCDEFGH", (BLUE, WHITE, BLUE, OTHER, WHITE, WHITE, BLUE, WHITE)))
# Explicit correlation, unrelated to the labels.
BUSINESS = dict(zip("ABCDEFGH", ("job-1", "job-1", "job-2", "job-3", "job-4", "job-5", "job-6", "job-7")))
WINDOW = "paper-window"

def need(value, detail):
    if not value:
        raise RuntimeError(detail)

def classify(expected, row):
    if row is None:
        return "MISSING"
    if row[2] is None:
        return "DIRECTION-UNKNOWN"
    if row[:2] != expected[:2]:
        return "INSTANCE"
    if row[3] != expected[3]:
        return "POINT"
    return "MATCH" if row[2] == expected[2] else "DIRECTION"

def audit(rows):
    accepted = {}
    for window, identity, row in rows:
        if window != WINDOW:
            continue
        need(identity in PLAN and identity not in accepted, "bad identity")
        accepted[identity] = row
    states = {i: classify(key, accepted.get(i)) for i, key in PLAN.items()}
    counts = Counter(PLAN[i] for i, state in states.items() if state == "MATCH")
    denom = Counter(PLAN.values())
    ratios = {key: Fraction(counts[key], n) for key, n in denom.items()}
    jobs = {BUSINESS[i] for i, state in states.items() if state == "MATCH"}
    cost = len(PLAN) + sum(2 if s == "MATCH" else 1 for s in states.values() if s != "MISSING")
    return states, ratios, jobs, cost

def oracle(key, row):
    if row is None:
        return "MISSING"
    mismatches = set()
    if row[0] != key[0] or row[1] != key[1]:
        mismatches.add("INSTANCE")
    if row[3] != key[3]:
        mismatches.add("POINT")
    if row[2] is None:
        mismatches.add("DIRECTION-UNKNOWN")
    elif row[2] != key[2]:
        mismatches.add("DIRECTION")
    return next((s for s in ("DIRECTION-UNKNOWN", "INSTANCE", "POINT", "DIRECTION") if s in mismatches), "MATCH")

def main():
    base = [(WINDOW, i, row) for i, row in [
        ("A", BLUE), ("B", WHITE), ("D", OTHER),
        ("E", WHITE[:3] + ("app",)),
        ("F", WHITE[:2] + (None, "edge")),
        ("H", ("studio", "white.0", "out", "edge")),
    ]]
    states, ratios, jobs, cost = first = audit(base)
    twin = [r for r in base if r[1] != "A"] + [(WINDOW, "E", WHITE)]
    # The positive witness for E replaces, not duplicates, the mistaken point.
    twin = [r for r in twin if not (r[1] == "E" and r[2][3] == "app")]
    ts, tr, tj, tc = audit(twin)
    checks = [
        list(states.values()) == "MATCH MATCH MISSING MATCH POINT DIRECTION-UNKNOWN MISSING INSTANCE".split(),
        ratios == {BLUE: Fraction(1, 3), OTHER: Fraction(1), WHITE: Fraction(1, 4)},
        jobs == {"job-1", "job-3"} and cost == 17,
        sum(s == "MATCH" for s in ts.values()) == 3 and len(tj) == 3,
        tr == {BLUE: Fraction(0), OTHER: Fraction(1), WHITE: Fraction(1, 2)} and tc == 16,
        audit(base + [("old-window", "G", BLUE)]) == first,
        audit(reversed(base)) == first,
        classify(BLUE, BLUE[:2] + ("out", "edge")) == "DIRECTION",
    ]
    need(all(checks), "fixed contrast")
    try:
        audit(base + [base[0]])
    except RuntimeError as exc:
        need(str(exc) == "bad identity", str(exc))
    else:
        raise RuntimeError("duplicate")
    total = 0
    rows = list(product(("studio", "annex"), ("blue.1", "white.1", "white.0"), ("in", "out", None), ("edge", "app"))) + [None]
    for key, row in product((BLUE, WHITE, OTHER), rows):
        need(classify(key, row) == oracle(key, row), (key, row))
        total += 1
    print("same 8 planned; matched 3/3; unique jobs 2/3; blue studio 1/3 -> 0; white 1/4 -> 1/2; costs 17/16")
    print(f"9 fixed checks; {total} independent label comparisons; synthetic only")

if __name__ == "__main__":
    main()
