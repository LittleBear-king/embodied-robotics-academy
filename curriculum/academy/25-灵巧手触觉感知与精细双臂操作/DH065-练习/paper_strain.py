from fractions import Fraction as F
from itertools import accumulate, product
import json
import numpy as np


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def scalar(lengths, deltas):
    strain = tuple(F(d) / length for length, d in zip(lengths, deltas))
    net = F(sum(deltas)) / sum(lengths)
    variation = sum(abs(d) for d in deltas) / sum(lengths)
    return strain, net, variation, max(map(abs, strain))


def numeric(lengths, deltas):
    p = np.array([0, *accumulate(lengths)], dtype=float)
    q = p + np.array([0, *accumulate(deltas)], dtype=float)
    ds = np.diff(q) - np.diff(p)
    strain = ds / np.diff(p)
    net = ((q[-1] - q[0]) - (p[-1] - p[0])) / (p[-1] - p[0])
    variation = np.abs(ds).sum() / (p[-1] - p[0])
    return strain, net, variation, np.max(np.abs(strain))


def interval(lengths, bands):
    low = [(b[0] - a[1]) / l for a, b, l in zip(bands, bands[1:], lengths)]
    high = [(b[1] - a[0]) / l for a, b, l in zip(bands, bands[1:], lengths)]
    total = ((bands[-1][0] - bands[0][1]) / sum(lengths),
             (bands[-1][1] - bands[0][0]) / sum(lengths))
    return low, high, total


def all_vertex_intervals(lengths, bands):
    p = np.array([0, *accumulate(lengths)], dtype=float)
    q = p + np.array(list(product(*bands)), dtype=float)
    slopes = (np.diff(q, axis=1) - np.diff(p)) / np.diff(p)
    totals = ((q[:, -1] - q[:, 0]) - (p[-1] - p[0])) / (p[-1] - p[0])
    return slopes.min(axis=0), slopes.max(axis=0), (totals.min(), totals.max())


def close(left, right):
    return np.allclose(np.array(left, float), np.array(right, float), rtol=0, atol=1e-12)


def main():
    plain = 0
    all_lengths = tuple(product((1, 2, 3), repeat=3))
    for lengths, deltas in product(all_lengths, product((F(-1,2), F(0), F(1,2)), repeat=3)):
        exact, alt = scalar(lengths, deltas), numeric(lengths, deltas)
        require(all(close(a, b) for a, b in zip(exact, alt)), "point mismatch")
        _, total, variation, peak = exact
        require(abs(total) <= variation <= peak, "cancellation inequality")
        plain += 1
    bounded = 0
    bands = ((F(-1,4), F(0)), (F(-1,4), F(1,4)), (F(0), F(1,4)))
    for lengths, paper in product(all_lengths, product(bands, repeat=4)):
        algebra = interval(lengths, paper)
        vertices = all_vertex_intervals(lengths, paper)
        require(all(close(a, b) for a, b in zip(algebra, vertices)), "interval witness mismatch")
        bounded += 1
    peaked = scalar((2, 2), (1, -1))
    shared = interval((2, 2), ((F(0), F(0)), (F(-1), F(1)), (F(0), F(0))))
    controls = (
        (peaked == ((F(1,2),-F(1,2)),0,F(1,2),F(1,2)), "net zero local excess"),
        (scalar((1,4), (F(1,2),F(1,2)))[1] == F(1,5), "length weights"),
        (scalar((1,1,1,1,1), (F(1,2),F(1,8),F(1,8),F(1,8),F(1,8)))[1] == F(1,5),
         "subdivision invariance of weighted net"),
        (shared == ([-F(1,2),-F(1,2)], [F(1,2),F(1,2)], (F(0),F(0))),
         "shared marker cancellation"),
        (F(3,5) <= F(1,10) + 3*F(1,5) and F(3,5)/4 > F(1,10), "unequal segment budget"),
        (numeric((1,2), (0,0))[1] == 0, "pure zero length variation"),
        ((1+F(1,2))*(1-F(1,3))-1 == 0, "sequential percentage composition"),
        ((1+F(1,2))*(1-F(1,3))-1 != F(1,2)-F(1,3), "stale denominator counterexample"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"point_cases": plain, "interval_cases": bounded, "controls": len(controls),
                      "tracks": ["Fraction", "NumPy_marker_differences"],
                      "scope": "fictional_grid_strip"}, sort_keys=True))


if __name__ == "__main__":
    main()
