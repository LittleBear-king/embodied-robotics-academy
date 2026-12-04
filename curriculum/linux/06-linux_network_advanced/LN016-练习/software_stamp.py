"""SYNTHETIC ONLY. Paper clocks, event logs and exact finite bounds."""
from dataclasses import dataclass, replace
from itertools import product, permutations

@dataclass(frozen=True)
class Stamp:
    run: int
    item: str
    stage: str
    domain: str
    tick: int
    seen: int

# All four endpoints are paper events; seen is capture-order coordinate.
SCHED, TX, RX, READ = "sched", "tx-sw", "rx-sw", "read"
a = (
    Stamp(1, "alpha", SCHED, "A1", 10, 3),
    Stamp(1, "alpha", TX, "A1", 18, 7),
    Stamp(1, "alpha", RX, "B1", 130, 5),
    Stamp(1, "alpha", READ, "B1", 137, 8),
)
b = (
    Stamp(1, "beta", SCHED, "A1", 11, 1),
    Stamp(1, "beta", TX, "A1", 14, 4),
    Stamp(1, "beta", RX, "B1", 123, 2),
    Stamp(1, "beta", READ, "B1", 124, 6),
)

def score(t1, t2, shift):
    if shift is None:
        return "NO_MAP"
    lo, hi = shift
    if lo > hi:
        return "BAD_MAP"
    floor, ceil = t2 - hi - t1, t2 - lo - t1
    if ceil < 0:
        return "CONFLICT"
    if floor < 0:
        return "OVERLAP"
    return floor, ceil

def audit(rows, item, map_key=("A1", "B1"), shift=(100, 104)):
    selected = tuple(r for r in rows if (r.run, r.item) == (1, item))
    stages = (SCHED, TX, RX, READ)
    matches = tuple(tuple(r for r in selected if r.stage == k) for k in stages)
    if any(len(x) > 1 for x in matches):
        return "AMBIGUOUS"
    if not all(matches):
        return "MISSING"
    s, t, r, u = (x[0] for x in matches)
    if s.domain != t.domain or r.domain != u.domain:
        return "LOCAL_DOMAIN"
    if s.tick > t.tick or r.tick > u.tick:
        return "REVERSED"
    span = score(t.tick, r.tick, shift if map_key == (t.domain, r.domain) else None)
    return t.tick - s.tick, span, u.tick - r.tick

def check(got, want):
    if got != want:
        raise AssertionError((got, want))

def queue(rows):
    waiting, table = set(), []
    for r in sorted(rows, key=lambda x: (x.tick, x.stage, x.item)):
        if r.stage == SCHED:
            waiting.add(r.item)
        else:
            waiting.remove(r.item)
        table.append((r.tick, r.stage, r.item, tuple(sorted(waiting))))
    return table

def main():
    rows = a + b
    qa = queue(tuple(r for r in rows if r.domain == "A1"))
    fixed = [
        (audit(rows, "alpha"), (8, (8, 12), 7)),
        (audit(rows, "beta"), (3, (5, 9), 1)),
        (audit(rows, "gamma"), "MISSING"),
        (audit(rows + (a[0],), "alpha"), "AMBIGUOUS"),
        (audit((replace(a[0], run=2),) + a[1:], "alpha"), "MISSING"),
        (audit((replace(a[0], domain="A2"),) + a[1:], "alpha"), "LOCAL_DOMAIN"),
        (audit((replace(a[0], tick=19),) + a[1:], "alpha"), "REVERSED"),
        (audit(rows, "alpha", ("A1", "B2")), (8, "NO_MAP", 7)),
        (audit(rows, "alpha", shift=None), (8, "NO_MAP", 7)),
        (audit(rows, "alpha", shift=(104, 100)), (8, "BAD_MAP", 7)),
        (audit(rows, "alpha", shift=(111, 115)), (8, "OVERLAP", 7)),
        (audit(rows, "alpha", shift=(113, 115)), (8, "CONFLICT", 7)),
        (audit(rows, "alpha", shift=(112, 112)), (8, (0, 0), 7)),
        ([r[-1] for r in qa], [("alpha",), ("alpha", "beta"), ("alpha",), ()]),
    ]
    for got, want in fixed:
        check(got, want)
    finite = 0
    for t1, t2, lo, hi in product(range(6), range(6), range(-2, 4), range(-2, 4)):
        if hi < lo:
            continue
        values = {t2-(t1+s) for s in range(lo, hi+1)}
        want = ("CONFLICT" if all(v < 0 for v in values) else
                "OVERLAP" if any(v < 0 for v in values) else (min(values), max(values)))
        check(score(t1, t2, (lo, hi)), want)
        finite += 1
    n = 0
    for order in permutations(rows):
        check(audit(order, "alpha"), (8, (8, 12), 7))
        check(audit(order, "beta"), (3, (5, 9), 1))
        n += 1
    check((finite, n), (756, 40320))
    print("SYNTHETIC ONLY: A and B logs, capture order")
    for r in sorted(rows, key=lambda x: x.seen):
        print(r.domain, r.run, r.item, r.stage, r.tick, r.seen)
    print("A queue history:", qa)
    print("intervals:", audit(rows, "alpha"), audit(rows, "beta"))
    print(f"{len(fixed)} fixed + {finite} finite bounds + {n} log permutations passed")

if __name__ == "__main__":
    main()
