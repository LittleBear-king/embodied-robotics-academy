from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product, permutations
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    env: int
    t: int
    behavior: str
    value: int


ROWS = tuple(Row(e, t, "old", v) for e, vs in enumerate(((1, 3, 5), (-1, 1, 11))) for t, v in enumerate(vs))


def partition(rows, width, behavior, dimensions):
    if not 0 < width:
        raise ValueError("invalid width")
    e_count, t_count = dimensions
    expected = {(e, t) for e in range(e_count) for t in range(t_count)}
    actual = {(r.env, r.t) for r in rows}
    if not expected or len(actual) != len(rows) or actual != expected:
        raise ValueError("incomplete or duplicate identities")
    if any(r.behavior != behavior for r in rows):
        raise ValueError("mixed behavior epoch")
    return [rows[i:i + width] for i in range(0, len(rows), width)]


def batch_means(chunks):
    return [F(sum(r.value for r in chunk), len(chunk)) for chunk in chunks]


def aggregate(rows, width, dims):
    chunks = partition(rows, width, "old", dims)
    ms = batch_means(chunks)
    return (sum(m * len(chunk) for m, chunk in zip(ms, chunks)) / len(rows),
            sum(ms) / len(ms))


def independent(rows, width):
    # Count coefficient of each row directly without slicing into groups.
    n = len(rows)
    steps = (n + width - 1) // width
    counts = tuple(min(width, n - (i // width) * width) for i in range(n))
    return (sum(F(r.value, n) for r in rows),
            sum(F(r.value, steps * c) for r, c in zip(rows, counts)))


def updates(chunks, weighted, initial=F(0)):
    # Paper recurrence, not a network or real optimizer.
    n = sum(map(len, chunks))
    x = initial
    for chunk, m in zip(chunks, batch_means(chunks)):
        alpha = F(len(chunk), n) if weighted else F(1, 2)
        x += alpha * (m - x)
    return x


def report():
    order = tuple(reversed(ROWS))
    chunks = partition(ROWS, 4, "old", (2, 3))
    reverse = partition(order, 4, "old", (2, 3))
    return {"rows": len(ROWS), "epochs_sampled": 1, "batch_sizes": list(map(len, chunks)),
            "row_and_batch_equal": list(map(str, aggregate(ROWS, 4, (2, 3)))),
            "reordered": list(map(str, aggregate(order, 4, (2, 3)))),
            "paper_recomputed": list(map(str, (updates(chunks, False), updates(reverse, False)))),
            "paper_scaled": list(map(str, (updates(chunks, True), updates(reverse, True)))),
            "no_hardware_or_training": True}


class Checks(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(aggregate(ROWS, 4, (2, 3)), (F(10, 3), F(4)))
        self.assertEqual(aggregate(tuple(reversed(ROWS)), 4, (2, 3)), (F(10, 3), F(3)))

    def test_enumerated(self):
        for ordering, width in product(permutations(ROWS), range(1, 8)):
            self.assertEqual(aggregate(ordering, width, (2, 3)), independent(ordering, width))

    def test_duplicate_missing(self):
        for rows in (ROWS[:-1], ROWS[:-1] + (ROWS[0],), ROWS + (ROWS[0],),
                     ROWS[:-1] + (replace(ROWS[-1], env=2),)):
            with self.assertRaises(ValueError):
                partition(rows, 4, "old", (2, 3))

    def test_mixed(self):
        with self.assertRaises(ValueError):
            partition(ROWS[:-1] + (replace(ROWS[-1], behavior="new"),), 4, "old", (2, 3))

    def test_recomputed(self):
        for rows, expected, weighted in ((ROWS, F(7, 2), F(26, 9)),
                                          (tuple(reversed(ROWS)), F(2), F(22, 9))):
            chunks = partition(rows, 4, "old", (2, 3))
            self.assertEqual(updates(chunks, False), expected)
            self.assertEqual(updates(chunks, True), weighted)

    def test_exact_fill(self):
        for width in (1, 2, 3, 6, 7):
            self.assertEqual(aggregate(ROWS, width, (2, 3)), (F(10, 3), F(10, 3)))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
