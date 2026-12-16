from bisect import bisect_right
from itertools import product

EDGES = (0, 3, 6, 9, 12)
SAMPLE = (0, 1, 2, 3, 3, 5, 6, 8, 9, 11, 12, 20)
QUANTILES = ((1, 4), (1, 2), (3, 4), (9, 10), (1, 1))


def histogram(values, starts=EDGES):
    if (not starts or starts[0] != 0
            or any(type(x) is not int for x in starts)
            or any(a >= b for a, b in zip(starts, starts[1:]))):
        raise ValueError("invalid edges")
    out = [0] * len(starts)
    for item in values:
        if type(item) is not int or item < 0:
            raise ValueError("invalid sample")
        out[bisect_right(starts, item) - 1] += 1
    return tuple(out)


def independent_bins(values):
    return tuple(sum(x in range(lo, hi) for x in values)
                 for lo, hi in zip(EDGES, EDGES[1:])) + (
                     sum(x >= EDGES[-1] for x in values),)


def rank(n, a, b):
    if not (type(a) is int and type(b) is int and 0 < a <= b and n >= 0):
        raise ValueError("invalid quantile")
    return (a * n + b - 1) // b if n else None


def bucket_interval(counts, starts, a, b):
    if len(counts) != len(starts) or any(x < 0 or type(x) is not int for x in counts):
        raise ValueError("invalid counts")
    target = rank(sum(counts), a, b)
    if target is None:
        return None
    total = 0
    for i, count in enumerate(counts):
        total += count
        if total >= target:
            hi = starts[i + 1] - 1 if i + 1 < len(starts) else None
            return starts[i], hi
    raise RuntimeError("rank not reached")


def direct_rank(values, a, b):
    ordered = sorted(values)
    for i, value in enumerate(ordered, 1):
        if i * b >= a * len(ordered):
            return i, value
    return None


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


counts = histogram(SAMPLE)
require(counts, (3, 3, 2, 2, 2), "hand buckets")
base = [(rank(len(SAMPLE), a, b), direct_rank(SAMPLE, a, b)[1],
         bucket_interval(counts, EDGES, a, b)) for a, b in QUANTILES]
require(base, [(3, 2, (0, 2)), (6, 5, (3, 5)), (9, 9, (9, 11)),
               (11, 12, (12, None)), (12, 20, (12, None))], "hand ranks")
require(histogram(EDGES), (1, 1, 1, 1, 1), "boundaries")
require(bucket_interval(histogram([]), EDGES, 1, 2), None, "empty histogram")
require(direct_rank([], 1, 2), None, "empty rank")

changed = (0, 1, 2, 3, 3, 3, 6, 8, 11, 11, 100, 101)
require(histogram(changed), counts, "lossy witness same buckets")
require(direct_rank(changed, 1, 2), (6, 3), "lossy witness changed median")

matrix = 0
for values in product((0, 2, 3, 8, 12, 20), repeat=4):
    h = histogram(values)
    require(h, independent_bins(values), "bin oracle")
    require(h, histogram(values[::-1]), "permutation")
    require(h, tuple(x + y for x, y in zip(histogram(values[:2]),
                                          histogram(values[2:]))), "partition")
    for a, b in QUANTILES:
        i, value = direct_rank(values, a, b)
        require(rank(len(values), a, b), i, "rank oracle")
        lo, hi = bucket_interval(h, EDGES, a, b)
        require(lo <= value and (hi is None or value <= hi), True, "bucket bound")
    matrix += 1

bad = [lambda: histogram([-1]), lambda: histogram([0], (0, 3, 3)),
       lambda: histogram([True]), lambda: rank(12, 0, 10),
       lambda: rank(12, 11, 10),
       lambda: bucket_interval((1, 1), EDGES, 1, 2)]
for probe in bad:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("invalid input accepted")

print("counts", *counts)
for (a, b), (i, value, (lo, hi)) in zip(QUANTILES, base):
    print(f"{a}/{b} rank={i} value={value} range={lo}:{hi if hi is not None else 'open'}")
print(f"matrix={matrix} rank_probes={matrix * len(QUANTILES)} invalid={len(bad)}")
