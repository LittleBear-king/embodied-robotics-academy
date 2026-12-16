"""Mathematics of invented classroom labels; no I/O except reporting."""
from itertools import product

def duty(close, duration, day, review=False):
    if review:
        return "review pending"
    if close is None:
        return "start not witnessed"
    return "inside floor" if day < close + duration else "floor elapsed"

def worlds(totals, limits):
    return [xs for xs in product(*(range(m + 1) for m in limits)) if sum(xs) in totals]

def check(label, observed, expected):
    if observed != expected:
        raise AssertionError(f"{label}: {observed!r} != {expected!r}")
    print(f"{label}: {observed}")

check("raw before boundary", duty(5, 3, 7), "inside floor")
check("raw at boundary", duty(5, 3, 8), "floor elapsed")
check("summary after raw floor", duty(5, 6, 8), "inside floor")
check("summary at boundary", duty(5, 6, 11), "floor elapsed")
check("review remains pending", duty(5, 3, 12, True), "review pending")
check("no witnessed closure", duty(None, 3, 12), "start not witnessed")
check("later closure is not creation", duty(7, 3, 8), "inside floor")

raw = (2, 0, 1)
total = sum(raw)
candidates = worlds({total}, (3, 3, 3))
check("summary total", total, 3)
check("summary candidate count", len(candidates), 10)
check("first table range", sorted({r[0] for r in candidates}), [0, 1, 2, 3])
check("any counter holds across summary", {any(r) for r in candidates}, {True})
check("zero at second table not recoverable", sorted({r[1] == 0 for r in candidates}), [False, True])
check("opaque catalogue entry carries no count", len(worlds(range(10), (3, 3, 3))), 64)
check("check a missing required object explicitly", {"raw", "sum"} - {"sum"}, {"raw"})
