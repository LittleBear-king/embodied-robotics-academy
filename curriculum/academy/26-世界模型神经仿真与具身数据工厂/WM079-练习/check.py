"""Exact bounded-grid exercise on fixed imaginary pigment cards."""
from collections import Counter
from fractions import Fraction as F
from itertools import product

GRID = tuple(range(7))
Q = tuple(F(v, 10) for v in (1, 2, 1, 2, 1, 2, 1))
ANCHORS = ((0, 2), (2, 4), (4, 6))
LOSS = ({0: 0, 2: 2, 4: 1}, {0: 2, 2: 0, 4: 1})


def equal(a, b, label):
    if a != b:
        raise ValueError(f"{label}: {a!r} != {b!r}")


def accounting(rows):
    if not rows or any(x not in GRID for x in rows):
        raise ValueError("nonempty grid rows required")
    counts = Counter(rows)
    return tuple(F(counts[x], len(rows)) for x in GRID), sum(Q[x] for x in counts)


def reference_accounting(rows):
    return (tuple(sum(F(mark == x, len(rows)) for mark in rows) for x in GRID),
            sum(weight for x, weight in zip(GRID, Q) if any(mark == x for mark in rows)))


def known(pairs, step):
    anchors = {}
    for x, y in pairs:
        if x in anchors and anchors[x] != y:
            raise ValueError("conflicting anchors")
        if x not in GRID or not 0 <= y <= 8:
            raise ValueError("invalid anchor")
        anchors[x] = y
    if not anchors or step < 0:
        raise ValueError("nonempty anchors and nonnegative step needed")
    if any(abs(a-b) > step*abs(i-j) for (i, a), (j, b) in product(anchors.items(), repeat=2)):
        raise ValueError("inconsistent shape")
    return anchors


def envelopes(anchors, step):
    lo = tuple(max(0, *(y-step*abs(x-a) for a, y in anchors.items())) for x in GRID)
    hi = tuple(min(8, *(y+step*abs(x-a) for a, y in anchors.items())) for x in GRID)
    return lo, hi


def admissible(curve, anchors, step):
    return (all(0 <= y <= 8 for y in curve)
            and all(curve[x] == y for x, y in anchors.items())
            and all(abs(a-b) <= step for a, b in zip(curve, curve[1:])))


def brute(anchors, step):
    missing = [x for x in GRID if x not in anchors]
    valid = []
    tried = 0
    for guess in product(range(9), repeat=len(missing)):
        vals = dict(anchors) | dict(zip(missing, guess))
        curve = tuple(vals[x] for x in GRID)
        tried += 1
        if admissible(curve, anchors, step):
            valid.append(curve)
    return tried, valid


def mean(curve):
    return sum(q*y for q, y in zip(Q, curve))


base = (0, 2, 4)
variants = (base, base*3, base + (0,)*4, base + (2,)*4, base + (5,))
for seq, want in zip(variants, (F(3, 10),)*4 + (F(1, 2),)):
    equal(accounting(seq), reference_accounting(seq), "independent accounting")
    equal(accounting(seq)[1], want, "target coverage")
equal(accounting(base)[0], accounting(base*3)[0], "uniform duplication")
equal(accounting(variants[2])[0][0], F(5, 7), "selective duplication")
equal(accounting(base)[0][5] == 0 and Q[5] > 0, True, "weighted hole")
for seq, target in zip(variants[:4], ((F(1), F(1)), (F(1), F(1)),
                                    (F(3, 7), F(11, 7)), (F(11, 7), F(3, 7)))):
    p, _ = accounting(seq)
    equal(tuple(sum(p[x]*loss[x] for x in base) for loss in LOSS), target, "row ranking")

anchors = known(ANCHORS, 2)
tried, feasible = brute(anchors, 2)
lo, hi = envelopes(anchors, 2)
equal(tried, 6561, "candidate count")
equal((lo, hi), (tuple(map(min, zip(*feasible))), tuple(map(max, zip(*feasible)))), "point cones")
equal((mean(lo), mean(hi)), (min(map(mean, feasible)), max(map(mean, feasible))), "sharp aggregate")
equal((mean(lo), mean(hi)), (F(17, 5), F(28, 5)), "hand calculation")
for witness in (lo, hi, (2, 3, 4, 5, 6, 7, 8), (2, 4, 4, 4, 6, 5, 4)):
    equal(admissible(witness, anchors, 2), True, "same anchors different completions")
after = envelopes(known(ANCHORS + ((5, 5),), 2), 2)
equal((after[0][6], after[1][6]), (3, 7), "a genuine new anchor narrows adjacent bounds")

for call, args, why in ((accounting, ((),), "nonempty"),
                        (known, (ANCHORS + ((2, 5),), 2), "conflicting anchors"),
                        (known, (((0, 0), (1, 8)), 2), "inconsistent shape")):
    try:
        call(*args)
    except ValueError as error:
        equal(why in str(error), True, "explicit invalid-input reason")
    else:
        raise ValueError("invalid input accepted")
print(f"{tried} candidate curves; {len(feasible)} admissible")
print("sharp weighted bounds:", mean(lo), "to", mean(hi))
print("copies, coverage, incompatible anchors, interpolation and extrapolation checked")
