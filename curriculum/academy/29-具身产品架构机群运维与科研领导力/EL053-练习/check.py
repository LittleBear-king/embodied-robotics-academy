from fractions import Fraction
from itertools import product


def classify(group, candidates, covered, window):
    a, b = window
    c, d = covered
    if not a < b or not c <= d:
        raise ValueError("invalid interval")
    if group not in ("A", "B"):
        return "unassigned"
    if candidates and all(a <= t < b for t in candidates):
        return "yes"
    if any(a <= t < b for t in candidates):
        return "unknown"
    return "no" if c <= a and d >= b else "unknown"


def ratio(group, end):
    fixture = [(1,), (3,), (5,), ()]
    states = [classify(group, t, (0, 6), (0, end)) for t in fixture]
    if "unknown" in states or "unassigned" in states:
        raise ValueError("incomplete fixture")
    return Fraction(states.count("yes"), len(states))


def bounds(s, f, m):
    n = s + f + m
    if min(s, f, m) < 0 or n == 0:
        raise ValueError("invalid count")
    return Fraction(s, n), Fraction(s + m, n)


def expect(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got} != {want}")
    print(f"{label}: {got}")


def run():
    expect("aligned short", (ratio("A", 4), ratio("B", 4)), (Fraction(1, 2),) * 2)
    expect("aligned long", (ratio("A", 6), ratio("B", 6)), (Fraction(3, 4),) * 2)
    expect("mismatch B-A", ratio("B", 6) - ratio("A", 4), Fraction(1, 4))
    expect("right endpoint", classify("A", [4], (0, 6), (0, 4)), "no")
    expect("left endpoint", classify("A", [0], (0, 6), (0, 4)), "yes")
    expect("window ambiguity", classify("A", [3, 4], (0, 6), (0, 4)), "unknown")
    expect("incomplete without event", classify("A", [], (0, 2), (0, 4)), "unknown")
    expect("incomplete with verified event", classify("A", [1], (0, 2), (0, 4)), "yes")
    expect("unassigned", classify("?", [1], (0, 6), (0, 4)), "unassigned")
    al, au = bounds(3, 2, 1)
    bl, bu = bounds(2, 1, 3)
    diffs = [Fraction(2 + sum(bits[1:]), 6) - Fraction(3 + bits[0], 6)
             for bits in product((0, 1), repeat=4)]
    expect("enumerated worlds", len(diffs), 16)
    expect("closed-form bounds", (min(diffs), max(diffs)), (bl - au, bu - al))
    expect("actual bounds", (min(diffs), max(diffs)), (Fraction(-1, 3), Fraction(1, 3)))


if __name__ == "__main__":
    run()
