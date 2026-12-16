"""Offline replay of imaginary colored paper cards."""
from fractions import Fraction as F
from itertools import product

BUCKETS = ("blue", "gold")
EDITION = "archive-v1"
WEIGHTS = {"alpha": (F(1, 2), F(1, 2)), "beta": (F(1, 4), F(3, 4))}
A = ((2, 2, 2), (8, 8, 3))  # planned, judged, correct
B = ((8, 8, 6), (2, 2, 0))
B_MISSING = (B[0], (2, 0, 0))


def equal(actual, want, name):
    if actual != want:
        raise ValueError(f"{name}: {actual!r} != {want!r}")


def weights_for(edition, name):
    if edition != EDITION or name not in WEIGHTS:
        raise ValueError("unrecognized frozen contract")
    return WEIGHTS[name]


def checked(cells, weights):
    if len(weights) != 2 or any(w < 0 for w in weights) or sum(weights) != 1:
        raise ValueError("weights must be nonnegative and sum to one")
    if len(cells) != 2 or any(not 0 <= s <= n <= N for N, n, s in cells):
        raise ValueError("invalid cell counters")
    if any(w > 0 and N == 0 for (N, _, _), w in zip(cells, weights)):
        raise ValueError("positive weight lacks a finite planned denominator")


def scores(cells, weights):
    checked(cells, weights)
    terms = [(w, N, n, s) for (N, n, s), w in zip(cells, weights) if w]
    return (sum(w*F(s, N) for w, N, n, s in terms),
            sum(w*F(s + N-n, N) for w, N, n, s in terms))


def paper_rows(cells):
    for bucket, (N, n, s) in zip(BUCKETS, cells):
        for i in range(N):
            yield (bucket, i, int(i < s) if i < n else None)


def complete_by_rows(cells, weights):
    totals = dict(zip(BUCKETS, (N for N, _, _ in cells)))
    by_weight = dict(zip(BUCKETS, weights))
    rows = tuple(paper_rows(cells))
    pending = [(b, i) for b, i, value in rows if value is None]
    values = []
    for bits in product((0, 1), repeat=len(pending)):
        replacement = dict(zip(pending, bits))
        values.append(sum(F(replacement[(b, i)] if val is None else val, totals[b])*by_weight[b]
                          for b, i, val in rows))
    return min(values), max(values)


def original(cells):
    return F(sum(s for _, _, s in cells), sum(n for _, n, _ in cells))


def breakdown(left, right):
    a = [F(n, sum(c[1] for c in left)) for _, n, _ in left]
    b = [F(n, sum(c[1] for c in right)) for _, n, _ in right]
    ar = [F(s, n) for _, n, s in left]
    br = [F(s, n) for _, n, s in right]
    return (sum(w*(x-y) for w, x, y in zip(a, ar, br)),
            sum((wa-wb)*y for wa, wb, y in zip(a, b, br)))


alpha, beta = (weights_for(EDITION, v) for v in ("alpha", "beta"))
equal((original(A), original(B)), (F(1, 2), F(3, 5)), "historical reversal")
equal((scores(A, alpha), scores(B, alpha)), ((F(11, 16),)*2, (F(3, 8),)*2), "alpha")
equal((scores(A, beta), scores(B, beta)), ((F(17, 32),)*2, (F(3, 16),)*2), "beta")
equal(breakdown(A, B), (F(7, 20), F(-9, 20)), "decomposition")
equal(original(A)-original(B), sum(breakdown(A, B)), "decomposition conservation")
equal(scores(B_MISSING, alpha), (F(3, 8), F(7, 8)), "missing gold")
equal(scores(B_MISSING, beta), (F(3, 16), F(15, 16)), "heavier missing gold")
equal(scores(((2, 2, 2), (0, 0, 0)), (F(1), F(0))), (F(1), F(1)), "zero weight")

tested = 0
for a0, a1, b0, b1 in product(range(4), repeat=4):
    ca, cb = ((3, 3, a0), (3, 3, a1)), ((3, 3, b0), (3, 3, b1))
    for w in (alpha, beta):
        left = scores(ca, w)
        right = scores(cb, w)
        equal(left, complete_by_rows(ca, w), "independent rows A")
        equal(right, complete_by_rows(cb, w), "independent rows B")
        if a0 >= b0 and a1 >= b1:
            equal(left[0] >= right[0], True, "shared weights preserve monotonicity")
        tested += 1

for cells in (B_MISSING, ((8, 6, 4), (2, 1, 1)), ((8, 0, 0), (2, 1, 0))):
    for w in (alpha, beta):
        equal(scores(cells, w), complete_by_rows(cells, w), "unknown completion")

tie_a, tie_b = ((10, 10, 9), (10, 10, 4)), ((10, 10, 6), (10, 10, 5))
equal(scores(tie_a, beta), scores(tie_b, beta), "boundary equality in heterogeneous example")
for call, args, message in (
    (weights_for, ("archive-v2", "alpha"), "unrecognized"),
    (scores, (A, (F(1), F(1))), "weights"),
    (scores, (((2, 2, 2), (0, 0, 0)), alpha), "denominator"),
    (scores, (((2, 2, 3), (1, 1, 0)), alpha), "counters"),
):
    try:
        call(*args)
    except ValueError as error:
        equal(message in str(error), True, "explicit rejection")
    else:
        raise ValueError("invalid contract accepted")
print(f"independent weighted comparisons: {tested}; six missingness comparisons")
print("historical:", original(A), original(B), "; alpha:", scores(A, alpha)[0], scores(B, alpha)[0])
print("missing gold under alpha:", *scores(B_MISSING, alpha))
print("reversal, unknown completion, sparse support and frozen-version controls passed")
