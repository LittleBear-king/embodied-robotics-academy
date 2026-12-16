"""Intervals are authored integer ticks; no runtime, clock reads, or deployment."""
from collections import Counter


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def audit(records, lo, hi, identity, clock):
    need(lo < hi, "window")
    changes = Counter()
    phase_sum = outside = foreign = 0
    for subject, domain, label, a, b in records:
        if (subject, domain) != (identity, clock):
            foreign += 1
            continue
        need(a < b, "interval")
        a, b = max(a, lo), min(b, hi)
        if a >= b:
            outside += 1
            continue
        phase_sum += b - a
        changes[a] += 1
        changes[b] -= 1
    coverage = overlap = active = 0
    prev = lo
    for tick in sorted(changes):
        duration = tick - prev
        if active:
            coverage += duration
        if active >= 2:
            overlap += duration
        active += changes[tick]
        prev = tick
    need(active == 0, "unbalanced")
    return hi - lo, phase_sum, coverage, overlap, hi - lo - coverage, foreign, outside


def main():
    fixture = [
        ("try1", "K", "setup", 0, 4),
        ("try1", "K", "parse", 2, 7),
        ("try1", "K", "prepare", 6, 9),
        ("try1", "K", "probe", 12, 16),
        ("try1", "K", "post", 16, 18),
        ("try1", "K", "left-only", -3, 1),
        ("try1", "K", "right-only", 17, 20),
        ("try1", "Other", "not-aligned", 9, 12),
        ("try2", "K", "wrong-attempt", 9, 12),
    ]
    expected = (16, 16, 13, 3, 3, 2, 2)
    result = audit(fixture, 1, 17, "try1", "K")
    need(result == expected, f"primary witness: {result}")
    need(audit(reversed(fixture), 1, 17, "try1", "K") == expected, "order witness")
    triple = [("try1", "K", str(i), 3, 5) for i in range(3)]
    need(audit(triple, 1, 7, "try1", "K") == (6, 6, 2, 2, 4, 0, 0),
         "triple overlap distinguishes excess from concurrent duration")
    touching = [("try1", "K", "left", 2, 4), ("try1", "K", "right", 4, 6)]
    need(audit(touching, 2, 6, "try1", "K") == (4, 4, 4, 0, 0, 0, 0),
         "touching endpoints do not overlap")
    try:
        audit([("try1", "K", "reversed", 4, 3)], 1, 17, "try1", "K")
    except ValueError as error:
        need(str(error) == "interval", "wrong rejection")
    else:
        raise RuntimeError("reversed endpoints not rejected")
    print("parent=16 phase_sum=16 union=13 overlap_duration=3 unclassified=3")
    print("foreign_identity_or_clock=2 outside_or_touching=2")
    print("permutation, triple overlap, touching endpoints, and reversed interval controls passed")
    print("authored ticks only; no clock reads, model loading or deployment")


if __name__ == "__main__":
    main()
