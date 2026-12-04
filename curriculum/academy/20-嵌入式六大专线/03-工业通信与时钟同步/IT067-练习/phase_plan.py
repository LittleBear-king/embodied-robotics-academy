from itertools import product

PERIOD = 20
OUTPUT = (14, 15)
GUARD = 2
PATH = ((1, 2), (1, 2), (2, 2), (1, 2))
EXPECTED = ("cell", 7, 4, "sample")


def window(sample, offsets, slot, guard):
    target = (slot[0] - guard, slot[1] - guard)
    ready = (sample[0] + sum(v[0] for v in offsets),
             sample[1] + sum(v[1] for v in offsets))
    margin = (target[0] - ready[1], target[1] - ready[0])
    status = "FIT" if margin[0] >= 0 else "MISS" if margin[1] < 0 else "UNCERTAIN"
    return ready, margin, status


def evidence(key, arrival, edge, cutoff, observed, expected=EXPECTED):
    if key != expected or arrival is None or edge is None:
        return "UNPROVEN"
    if arrival > edge or edge < cutoff[0] or edge > cutoff[1]:
        return "UNPROVEN"
    if edge - arrival < GUARD:
        return "INELIGIBLE"
    return "CONFIRMED" if observed == expected else "UNPROVEN"


def main():
    s = (2, 3)
    k = EXPECTED
    old = ("cell", 6, 4, "sample")
    previous = ("cell", 7, 3, "sample")
    baseline = ((7, 11), (1, 6), "FIT")
    fixed = [
        (window(s, PATH, OUTPUT, GUARD), baseline),
        (window((3, 4), PATH, OUTPUT, GUARD), ((8, 12), (0, 5), "FIT")),
        (window((4, 5), PATH, OUTPUT, GUARD), ((9, 13), (-1, 4), "UNCERTAIN")),
        (window((9, 10), PATH, OUTPUT, GUARD), ((14, 18), (-6, -1), "MISS")),
        (window(s, PATH, (13, 14), GUARD), ((7, 11), (0, 5), "FIT")),
        (window(s, PATH, (12, 13), GUARD), ((7, 11), (-1, 4), "UNCERTAIN")),
        (window(s, PATH, (34, 35), GUARD), ((7, 11), (21, 26), "FIT")),
        (evidence(k, 12, 14, OUTPUT, k), "CONFIRMED"),
        (evidence(k, 13, 14, OUTPUT, k), "INELIGIBLE"),
        (evidence(k, 13, 15, OUTPUT, k), "CONFIRMED"),
        (evidence(old, 11, 14, OUTPUT, k), "UNPROVEN"),
        (evidence(previous, 11, 14, OUTPUT, k), "UNPROVEN"),
        (evidence(k, 11, 14, OUTPUT, previous), "UNPROVEN"),
        (evidence(k, 11, 14, OUTPUT, None), "UNPROVEN"),
        (evidence(k, None, 14, OUTPUT, k), "UNPROVEN"),
        (evidence(k, 11, None, OUTPUT, k), "UNPROVEN"),
        (evidence(k, 11, 16, OUTPUT, k), "UNPROVEN"),
        (evidence(k, 15, 14, OUTPUT, k), "UNPROVEN"),
        (evidence(k, 11, 34, OUTPUT, k), "UNPROVEN"),
    ]
    for i, (got, expected) in enumerate(fixed, 1):
        if got != expected:
            raise AssertionError((i, got, expected))

    grid = 0
    for lo, span, a, b, p, width, guard in product(
            range(1, 8), range(3), range(3), range(4),
            range(7, 17), range(3), range(4)):
        sample = (lo, lo + span)
        offsets = ((a, a + 1), (b, b + 2))
        slot = (p, p + width)
        histories = [(x+y+z, edge-guard-(x+y+z))
                     for x, y, z, edge in product(range(lo, lo+span+1),
                                                   (a, a+1), range(b, b+3),
                                                   range(p, p+width+1))]
        ready, margin = zip(*histories)
        votes = {m >= 0 for m in margin}
        want = ((min(ready), max(ready)), (min(margin), max(margin)),
                "FIT" if votes == {True} else "MISS" if votes == {False} else "UNCERTAIN")
        got = window(sample, offsets, slot, guard)
        if got != want:
            raise AssertionError((sample, offsets, slot, guard, got, want))
        grid += 1
    print("SYNTHETIC ONLY: abstract cycle plan and tagged evidence, no clock or interfaces")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent schedule contrasts")


if __name__ == "__main__":
    main()
