"""Bounds of fictional paper strokes over rational closed parameter windows."""
from fractions import Fraction as F
from itertools import product
import json


def stationary(a, b, c, lo, hi):
    ts = [lo, hi]
    if a:
        t = -b / (2 * a)
        if lo < t < hi:
            ts.append(t)
    scores = [(a * t + b) * t + c for t in ts]
    return min(scores), max(scores)


def completed(a, b, c, lo, hi):
    if not a:
        return tuple(sorted((b * lo + c, b * hi + c)))
    mid = -b / (2 * a)
    distances = sorted((abs(lo - mid), abs(hi - mid)))
    if lo <= mid <= hi:
        distances[0] = F(0)
    baseline = c - b * b / (4 * a)
    return tuple(sorted(baseline + a * distance**2 for distance in distances))


def main():
    cases = (
        ("arch", (-4, 4, 0, 0, 1), (0, 1)),
        ("valley", (4, -4, 1, 0, 1), (0, 1)),
        ("linear", (0, -3, 1, 0, 2), (-5, 1)),
        ("outside", (1, -4, 4, 0, 1), (1, 4)),
        ("point", (1, 2, 3, 1, 1), (6, 6)),
    )
    outcomes = {}
    for name, args, expected in cases:
        converted = tuple(F(x) for x in args)
        if stationary(*converted) != expected or completed(*converted) != expected:
            raise RuntimeError(name)
        outcomes[name] = list(map(str, expected))
    n = 0
    for a, b, c in product(range(-2, 3), repeat=3):
        for lo, hi in ((-1, 1), (0, 1), (-2, -1), (F(1, 4), F(3, 4)), (0, 0)):
            args = tuple(F(x) for x in (a, b, c, lo, hi))
            if stationary(*args) != completed(*args):
                raise RuntimeError(args)
            n += 1
    print(json.dumps({"cases": outcomes, "finite_crosscheck": n}, sort_keys=True))


if __name__ == "__main__":
    main()
