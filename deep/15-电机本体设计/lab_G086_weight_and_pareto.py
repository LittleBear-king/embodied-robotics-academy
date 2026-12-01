"""Offline, dimensionless candidate scores; not a design, operating or performance claim."""
from fractions import Fraction as F

POINTS = {"A": (2, 8), "B": (6, 4), "C": (5, 7), "D": (3, 9)}


def score(values, weights):
    if any(v is None for v in values + weights):
        return None
    if len(values) != len(weights) or min(weights) < 0 or sum(weights) != 1:
        raise ValueError("invalid paper weights")
    return sum(v * w for v, w in zip(values, weights, strict=True))


def dominates(a, b):
    return all(x <= y for x, y in zip(a, b, strict=True)) and a != b


def compare(points, w):
    results = {name: score(row, (w, 1 - w)) for name, row in points.items()}
    if any(v is None for v in results.values()):
        return None
    best = min(results.values())
    return tuple(name for name in results if results[name] == best)


def verify():
    survivors = {k for k, b in POINTS.items() if not any(dominates(a, b) for a in POINTS.values())}
    assert survivors == {"A", "B", "C"}
    assert dominates(POINTS["A"], POINTS["D"])
    mix = tuple(F(a + b, 2) for a, b in zip(POINTS["A"], POINTS["B"], strict=True))
    assert mix == (4, 6) and all(x < y for x, y in zip(mix, POINTS["C"], strict=True))
    # Independent affine identity defines the crossover for the entire interval.
    for w in [F(k, 36) for k in range(37)]:
        a, b, c, d = [score(p, (w, 1 - w)) for p in POINTS.values()]
        assert (a, b, c, d) == (8 - 6*w, 4 + 2*w, 7 - 2*w, 9 - 6*w)
        expected = ("B",) if w < F(1, 2) else ("A",) if w > F(1, 2) else ("A", "B")
        assert compare(POINTS, w) == expected
    assert compare(POINTS | {"missing": (None, 4)}, F(1, 2)) is None
    assert score((2, 8), (None, F(1, 2))) is None
    print("PASS: independent affine crossover, 3 Pareto survivors, unsupported discrete C, missing remains unknown")
    print("Synthetic workload only; no real topology comparison, rating, manufacture or operations.")


if __name__ == "__main__":
    verify()
