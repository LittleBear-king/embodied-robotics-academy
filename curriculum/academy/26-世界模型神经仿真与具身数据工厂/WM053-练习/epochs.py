"""Synthetic paper-counter calibration, bounded integer toy model."""
from itertools import product

SLOPES = (1, 2, 3)
INTS = tuple(range(-2, 3))
DOMAIN = tuple(range(4))


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(epochs, observations, queries):
    seen = set()
    for epoch, x, lo, hi in observations:
        need(epoch in epochs, "unknown epoch")
        need(type(x) is int and x in DOMAIN, "invalid stamp")
        need(type(lo) is type(hi) is int and lo <= hi, "invalid interval")
        need((epoch, x) not in seen, "duplicate observation")
        seen.add((epoch, x))
    for epoch, x in queries:
        need(epoch in epochs, "unknown epoch")
        need(type(x) is int and x in DOMAIN, "invalid stamp")
        xs = [p for e, p in seen if e == epoch]
        need(bool(xs) and min(xs) <= x <= max(xs), "outside observed span")


def by_projection(epochs, observations, queries):
    validate(epochs, observations, queries)
    out = []
    for epoch, x in queries:
        obs = [(p, lo, hi) for e, p, lo, hi in observations if e == epoch]
        possible = []
        for a in SLOPES:
            lower = max([min(INTS)] + [lo - a * p for p, lo, hi in obs])
            upper = min([max(INTS)] + [hi - a * p for p, lo, hi in obs])
            if lower <= upper:
                possible.append((a * x + lower, a * x + upper, upper - lower + 1))
        out.append((min(p[0] for p in possible), max(p[1] for p in possible),
                    sum(p[2] for p in possible)) if possible else None)
    return out


def by_enumeration(epochs, observations, queries):
    validate(epochs, observations, queries)
    out = []
    for epoch, x in queries:
        candidates = [
            a * x + b for a, b in product(SLOPES, INTS)
            if all(e != epoch or lo <= a * p + b <= hi
                   for e, p, lo, hi in observations)
        ]
        out.append((min(candidates), max(candidates), len(candidates)) if candidates else None)
    return out


def reject(epochs, obs, queries, reason):
    for method in (by_projection, by_enumeration):
        try:
            method(epochs, obs, queries)
        except ValueError as exc:
            need(str(exc) == reason, "wrong rejection reason")
        else:
            raise RuntimeError("invalid ledger accepted")


def main():
    epochs = ("first", "reset")
    worked = [
        ("first", 0, 0, 0), ("first", 2, 4, 4),
        ("reset", 0, 1, 1), ("reset", 2, 3, 3),
    ]
    q = [("first", 1), ("reset", 1)]
    loose = [("first", 0, 0, 1), ("first", 2, 3, 5)]
    infeasible = [("first", 0, 0, 0), ("first", 2, 3, 3)]
    for method in (by_projection, by_enumeration):
        need(method(epochs, worked, q) == [(2, 2, 1), (2, 2, 1)], "epoch fit")
        need(method(epochs, worked, [("first", 0), ("reset", 0)])
             == [(0, 0, 1), (1, 1, 1)], "reset identity")
        need(method(epochs, loose, q[:1]) == [(2, 3, 3)], "uncertainty envelope")
        need(method(epochs, infeasible, q[:1]) == [None], "incompatible lattice")
    reject(epochs, worked + worked[:1], q, "duplicate observation")
    reject(epochs, worked, [("first", 3)], "outside observed span")
    reject(epochs, worked, [("third", 1)], "unknown epoch")
    reject(epochs, worked, [("first", True)], "invalid stamp")
    reject(epochs, [("first", 0, 2, 1)], [], "invalid interval")
    reject(epochs, worked[:2], [("reset", 0)], "outside observed span")
    spans = [(a, a + w) for a, w in product(range(-2, 7), (0, 1))]
    count = 0
    for triple in product(spans, repeat=3):
        record = [("first", p, lo, hi) for p, (lo, hi) in zip((0, 1, 3), triple)]
        record += worked[2:]
        queries = [("first", i) for i in DOMAIN] + [("reset", 1)]
        need(by_projection(epochs, record, queries) ==
             by_enumeration(epochs, record[::-1], queries), "dual mismatch")
        count += 1
    print("finite_cases", count)
    print("format_or_scope_negatives", 6)
    print("contradiction_cases", 1)
    print("loose_projection", by_projection(epochs, loose, q[:1])[0])


if __name__ == "__main__":
    main()
