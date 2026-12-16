"""Exact arithmetic on an invented paper-compilation exercise."""

from fractions import Fraction
from itertools import groupby, product


def check(condition, diagnostic):
    if not condition:
        raise RuntimeError(diagnostic)


def eligible(rows, bound):
    labels = [r[0] for r in rows]
    if len(set(labels)) != len(labels) or bound < 0:
        raise ValueError("duplicate label or invalid bound")
    if any(any(type(x) is not int or x < 0 for x in r[1:]) for r in rows):
        raise ValueError("expected nonnegative integer costs")
    return tuple(r for r in rows if r[1] <= bound)


def pareto(rows):
    return {
        name for name, _, cross, reprint in rows
        if not any(
            a <= cross and b <= reprint and (a < cross or b < reprint)
            for _, _, a, b in rows
        )
    }


def scan(rows):
    result = set()
    best = None
    for _, same in groupby(sorted(rows, key=lambda r: r[2]), key=lambda r: r[2]):
        group = tuple(same)
        least = min(r[3] for r in group)
        if best is None or least < best:
            result.update(r[0] for r in group if r[3] == least)
            best = least
    return result


def weighted(rows, rate):
    if rate <= 0:
        raise ValueError("positive rate required")
    scores = {r[0]: r[2] * rate + r[3] for r in rows}
    return {name for name, score in scores.items() if score == min(scores.values())}


def constrained(rows, max_cross):
    within = tuple(r for r in rows if r[2] <= max_cross)
    return {r[0] for r in within if r[3] == min(a[3] for a in within)}


def main():
    rows = (
        ("A", 5, 1, 8), ("B", 5, 3, 6), ("C", 6, 5, 1), ("D", 6, 5, 1),
        ("E", 5, 4, 7), ("F", 4, 5, 5), ("G", 7, 0, 0),
    )
    for cap, expect in ((4, "F"), (5, "ABF"), (6, "ABCD"), (7, "G")):
        good = eligible(rows, cap)
        check(pareto(good) == scan(good) == set(expect), ("manual bound", cap))
    six = eligible(rows, 6)
    for rate, expect in ((Fraction(1), "CD"), (Fraction(7, 4), "ACD"), (Fraction(2), "A")):
        check(weighted(six, rate) == set(expect), ("manual weight", rate))
    check(constrained(six, 3) == {"B"}, "manual extra limit")
    print("caps 4..7: F ABF ABCD G")
    print("weights 1,7/4,2: CD ACD A; cross at most 3: B")
    rejects = 0
    for function, args in (
        (eligible, (rows + (rows[0],), 6)),
        (eligible, ((("Z", 2, -1, 0),), 6)),
        (weighted, (six, Fraction(0))),
    ):
        try:
            function(*args)
        except ValueError:
            rejects += 1
        else:
            raise RuntimeError("invalid input accepted")
    values = tuple(product((1, 2), range(3), range(3)))
    matrices = comparisons = 0
    for triple in product(values, repeat=3):
        subset = tuple((name, *values) for name, values in zip("XYZ", triple))
        matrices += 1
        for cap in range(3):
            viable = eligible(subset, cap)
            check(pareto(viable) == scan(viable), (subset, cap))
            comparisons += 1
    check((matrices, comparisons) == (5832, 17496), "incomplete matrix")
    print(f"invalid inputs={rejects}; matrices={matrices}; frontier checks={comparisons}")


if __name__ == "__main__":
    main()
