from itertools import product
import json
import numpy as np


def require(ok, description):
    if not ok:
        raise RuntimeError(description)


def recurrence(bound, x0, tickets, store_overflow):
    x = x0
    visible = [x0]
    for u in tickets:
        x += u
        shown = min(bound, max(-bound, x))
        if not store_overflow:
            x = shown
        visible.append(shown)
    return tuple(visible)


def independent(bound, x0, tickets, store_overflow):
    if store_overflow:
        return tuple(np.clip(np.cumsum([x0, *tickets]), -bound, bound))
    grid = np.arange(-bound, bound + 1, dtype=np.int64)
    mapping = grid.copy()
    output = [x0]
    for u in tickets:
        transition = np.where(grid + u < -bound, -bound, grid + u)
        transition = np.where(transition > bound, bound, transition)
        mapping = transition[mapping + bound]
        output.append(mapping[x0 + bound])
    return tuple(output)


def first_exit(seq, boundary):
    return next((i for i, x in enumerate(seq[1:], 1) if x != boundary), None)


def main():
    count = 0
    for b in range(1, 4):
        for x0, keep, tickets in product(
            range(-b, b + 1), (False, True), product(range(-2, 3), repeat=4)
        ):
            x = recurrence(b, x0, tickets, keep)
            y = independent(b, x0, tickets, keep)
            require(x == y, f"per-row mismatch: {b}, {x0}, {keep}, {tickets}")
            count += 1

    tests = (
        (recurrence(3, 0, (2, 2, 2, -1, -1, -1, -1), True)
         == (0, 2, 3, 3, 3, 3, 3, 2), "reverse delay including equality"),
        (recurrence(3, 0, (2, 2, 2, -1, -1, -1, -1), False)
         == (0, 2, 3, 3, 2, 1, 0, -1), "reverse immediate on visible ledger"),
        (recurrence(3, 3, (1, -1), False) != recurrence(3, 3, (-1, 1), False),
         "order cannot be erased"),
        (recurrence(3, 3, (1, -1), True)[-1] == recurrence(3, 3, (-1, 1), True)[-1],
         "terminal net total is unchanged"),
        (first_exit(recurrence(3, 3, (0, 0, -1), False), 3) == 3, "zero tickets"),
        (first_exit(recurrence(3, 3, (-9,), False), 3) == 1, "cross to opposite rim"),
        (recurrence(3, 0, (-2, -2, -2, 1, 1, 1, 1), True) ==
         tuple(-n for n in recurrence(3, 0, (2, 2, 2, -1, -1, -1, -1), True)),
         "sign mirror"),
        (first_exit((3, 3, 3), 3) is None, "offline record is right-censored"),
        (recurrence(3, 0, (5, -8, 3), False) == (0, 3, -3, 0),
         "cancelled net overflow"),
    )
    for ok, label in tests:
        require(ok, label)
    print(json.dumps({"evidence": "synthetic", "cases": count, "controls": len(tests),
                      "recurrence_vs_tables": "pass"}, sort_keys=True))


if __name__ == "__main__":
    main()
