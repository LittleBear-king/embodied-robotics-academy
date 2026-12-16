"""Finite paper-only fairness checks. Costs are invented counters."""

from fractions import Fraction
from itertools import product

CELLS = ((1, "blank"), (1, "ready"), (3, "blank"), (3, "ready"))
A = dict(zip(CELLS, (32, 24, 20, 18)))
B = dict(zip(CELLS, (28, 22, 26, 16)))


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def align(a, b):
    if set(a) != set(CELLS) or set(b) != set(CELLS):
        raise ValueError("all four corresponding cells are required")
    return tuple(a[k] - b[k] for k in CELLS)


def weights(values):
    if len(values) != 4 or any(x < 0 for x in values) or not sum(values):
        raise ValueError("four nonnegative weights with positive total required")
    return tuple(Fraction(x, sum(values)) for x in values)


def weighted_cells(a, b, raw):
    delta, w = align(a, b), weights(raw)
    return sum(x * y for x, y in zip(delta, w))


def weighted_methods(a, b, raw):
    w = weights(raw)
    a_mean = sum(a[k] * p for k, p in zip(CELLS, w))
    b_mean = sum(b[k] * p for k, p in zip(CELLS, w))
    return a_mean - b_mean


def interaction(method):
    single_blank, single_ready, triple_blank, triple_ready = (method[k] for k in CELLS)
    by_batch = (triple_ready - single_ready) - (triple_blank - single_blank)
    by_readiness = (triple_ready - triple_blank) - (single_ready - single_blank)
    check(by_batch == by_readiness, "interaction orientation")
    return by_batch


def main():
    check(align(A, B) == (4, 2, -6, 2), "fixed cells")
    check(A[(3, "ready")] - B[(1, "blank")] == -10, "unfair example")
    check(weighted_cells(A, B, (1, 1, 1, 1)) == Fraction(1, 2), "equal weighting")
    check(weighted_cells(A, B, (1, 1, 3, 1)) == Fraction(-5, 3), "concentrated weighting")
    check(weighted_cells(A, B, (3, 3, 4, 3)) == 0, "threshold")
    check((interaction(A), interaction(B)) == (6, -4), "fixed interaction")
    check((A[(3, "ready")] + 7, B[(3, "ready")] + 7) == (25, 23), "first batch setup")
    check(7 + 3 * A[(3, "ready")] > 3 * A[(3, "blank")], "not yet paid back")
    check(7 + 4 * A[(3, "ready")] < 4 * A[(3, "blank")], "paid back in four")
    print("cell deltas: 4 2 -6 2; unfair cross-cell delta: -10")
    print("equal=1/2; concentrated=-5/3; threshold=4/13")
    print("interactions=6,-4; first closed triple totals=25,23")
    invalid = 0
    for a, b, raw in (
        (A, {}, (1, 1, 1, 1)),
        (A, B, (1, -1, 1, 1)),
        (A, B, (0, 0, 0, 0)),
    ):
        try:
            weighted_cells(a, b, raw)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid table accepted")
    choices = tuple(s for s in product((0, 1), repeat=4) if any(s)) + ((1, 1, 3, 1),)
    checked = 0
    for sample in product((0, 1), repeat=8):
        a, b = dict(zip(CELLS, sample[:4])), dict(zip(CELLS, sample[4:]))
        for raw in choices:
            check(weighted_cells(a, b, raw) == weighted_methods(a, b, raw), (sample, raw))
            checked += 1
    check((checked, invalid) == (4096, 3), "incomplete fixture coverage")
    print(f"independent comparisons={checked}; invalid cases rejected={invalid}")


if __name__ == "__main__":
    main()
