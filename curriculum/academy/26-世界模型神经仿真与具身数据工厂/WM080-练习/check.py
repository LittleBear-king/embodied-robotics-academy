"""Exact paper-only contingency tables. No external inputs."""
from collections import Counter
from fractions import Fraction as F
from itertools import product

KEYS = tuple(product(range(2), repeat=2))
SOURCE = (6, 2, 2, 6)
A = (15, 5, 3, 9)
B = (9, 1, 3, 3)
C = (5, 5, 3, 3)
D = (2, 6, 6, 2)


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def probability(table):
    if len(table) != len(KEYS) or any(v < 0 for v in table) or sum(table) <= 0:
        raise ValueError("positive valid table required")
    return tuple(F(v, sum(table)) for v in table)


def marginal(distribution, axis):
    return tuple(sum(p for key, p in zip(KEYS, distribution) if key[axis] == k)
                 for k in range(2))


def conditional(distribution, axis):
    totals = marginal(distribution, axis)
    return tuple(tuple(next(p for key, p in zip(KEYS, distribution)
                            if key[axis] == k and key[1-axis] == j) / totals[k]
                       for j in range(2)) if totals[k] else None for k in range(2))


def from_expanded(table):
    rows = [key for key, n in zip(KEYS, table) for _ in range(n)]
    counts = Counter(rows)
    prob = tuple(F(counts[key], len(rows)) for key in KEYS)
    margins, conditions = [], []
    for axis in (0, 1):
        buckets = [[row[1-axis] for row in rows if row[axis] == k] for k in (0, 1)]
        margins.append(tuple(F(len(b), len(rows)) for b in buckets))
        conditions.append(tuple(tuple(F(b.count(j), len(b)) for j in (0, 1)) if b else None
                                for b in buckets))
    return prob, tuple(margins), tuple(conditions)


def tv(a, b):
    return sum(abs(x-y) for x, y in zip(a, b))/2


def tv_subsets(a, b):
    return max(abs(sum(x-y for x, y, use in zip(a, b, flags) if use))
               for flags in product((0, 1), repeat=len(a)))


def correct(distribution):
    return sum(p for key, p in zip(KEYS, distribution) if key[0] == key[1])


def verdict(source, target):
    x, y = (marginal(source, 0), marginal(source, 1))
    u, v = (marginal(target, 0), marginal(target, 1))
    rows_same = conditional(source, 0) == conditional(target, 0)
    cols_same = conditional(source, 1) == conditional(target, 1)
    return x != u and rows_same, y != v and cols_same, not rows_same


for table in (SOURCE, A, B, C, D, tuple(2*k for k in SOURCE), (8, 0, 0, 8), (12, 0, 0, 4), (0, 0, 2, 4)):
    dist = probability(table)
    equal((dist, tuple(marginal(dist, i) for i in (0, 1)),
           tuple(conditional(dist, i) for i in (0, 1))), from_expanded(table), "independent table check")

p = probability(SOURCE)
for table, flags, diff, accuracy in (
    (A, (True, False, False), F(1, 8), F(3, 4)),
    (B, (False, True, True), F(1, 4), F(3, 4)),
    (C, (False, False, True), F(1, 4), F(1, 2)),
    (D, (False, False, True), F(1, 2), F(1, 4)),
):
    q = probability(table)
    equal(verdict(p, q), flags, "nonexclusive shift descriptions")
    equal(tv(p, q), diff, "closed total variation")
    equal(tv_subsets(p, q), diff, "event-enumerated total variation")
    equal(correct(q), accuracy, "fixed scoring rule")
    equal(abs(correct(p)-correct(q)) <= diff, True, "score bound")

for table in (A, B, C):
    q = probability(table)
    equal(marginal(q, 0), (F(5, 8), F(3, 8)), "identical unlabelled observations")
    equal(tv(marginal(p, 0), marginal(q, 0)), F(1, 8), "input TV")
equal(tuple(marginal(probability(D), i) for i in (0, 1)),
      tuple(marginal(p, i) for i in (0, 1)), "double-margin negative control")
equal(tv(p, probability(tuple(2*k for k in SOURCE))), 0, "doubling counts is not a shift")
equal(verdict(probability((8, 0, 0, 8)), probability((12, 0, 0, 4))),
      (True, True, False), "disconnected support permits both")
equal(conditional(probability((0, 0, 2, 4)), 0)[0], None, "undefined row")


def candidate_tables(label_total=None):
    return [(3+a, 7-a, 1+b, 5-b)
            for a, b in product(range(7), range(5))
            if label_total is None or 4+a+b == label_total]


def bounds(tables):
    if not tables:
        raise ValueError("no compatible completions")
    scores = [correct(probability(table)) for table in tables]
    return min(scores), max(scores)


free = candidate_tables()
with_total = candidate_tables(12)
equal(len(free), 35, "all incomplete completions")
equal(len(with_total), 3, "bound to verified label total")
equal(bounds(free), (F(1, 4), F(7, 8)), "unrestricted sharp endpoints")
equal(bounds(with_total), (F(1, 2), F(3, 4)), "sharp endpoints with label total")
# Independent reparameterization of complete 2x2 table by its top-left corner.
reference = [(k, 10-k, 12-k, k-6) for k in range(17)
             if k >= 3 and 10-k >= 1 and 12-k >= 1 and k-6 >= 1]
equal(sorted(with_total), reference, "independent one-cell parameterization")
try:
    bounds(candidate_tables(17))
except ValueError:
    pass
else:
    raise ValueError("impossible fixed total was accepted")
print("exact row/column and event-TV checks passed; same input margin, different worlds")
print(f"partial completions: {len(free)} unrestricted, {len(with_total)} with verified label total")
print("sharp score ranges:", *bounds(free), "and", *bounds(with_total))
