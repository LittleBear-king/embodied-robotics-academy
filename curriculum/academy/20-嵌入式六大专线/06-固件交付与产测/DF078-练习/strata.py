"""Paper-only paired summaries of an integer-valued 2x2x2 table."""
from fractions import Fraction as F
from itertools import product


def paired(cells, axis, weights=(F(1, 4),) * 4):
    if type(axis) is not int or axis not in range(3):
        raise ValueError("axis must be 0, 1 or 2")
    if (len(weights) != 4 or any(type(w) is not F or w < 0 for w in weights)
            or sum(weights) != 1):
        raise ValueError("need four nonnegative exact weights summing to one")
    for key, outcome in cells.items():
        if (type(key) is not tuple or len(key) != 3 or type(outcome) is not int
                or any(type(v) is not int or v not in (0, 1) for v in key)):
            raise ValueError("invalid cell")

    differences = []
    for other in product((0, 1), repeat=2):
        old = other[:axis] + (0,) + other[axis:]
        new = other[:axis] + (1,) + other[axis:]
        differences.append(cells[new] - cells[old] if old in cells and new in cells else None)
    support = [(d, w) for d, w in zip(differences, weights) if w > 0]
    index = None if any(d is None for d, _ in support) else sum(d*w for d, w in support)
    return tuple(differences), index
