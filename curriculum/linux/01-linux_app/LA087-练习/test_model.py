from fractions import Fraction
import itertools
import unittest
from model import load, review


class PairedTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        expected = [("paper-within", (2, 2, 2, 2), 2, 2), ("peak-over", (0, 0, 2, 6), 2, 6)]
        for values, want in zip(d["modes"].values(), expected):
            self.assertEqual(review(d["contract"], [[*p, v] for p, v in zip(d["pairs"], values)]), want)

    def test_grid(self):
        d = load()
        options = ((-1, 0, 2, 3, 6, None),) * 4
        for changes in itertools.product(*options):
            rows = [[*p, (None if step is None else p[-1] + step)] for p, step in zip(d["pairs"], changes)]
            if None in changes:
                self.assertEqual(review(d["contract"], rows), ("incomplete", (), None, None))
            else:
                deepest = sorted(changes)[-1]
                kind = "peak-over" if any(step > 3 for step in changes) else "paper-within"
                self.assertEqual(review(d["contract"], rows), (kind, changes, Fraction(sum(changes), 4), deepest))

    def test_scope_and_input_order(self):
        d = load()
        c = d["contract"]
        rows = [[*p, v] for p, v in zip(d["pairs"], d["modes"]["even"])]
        wrong_generation = [*rows[0]]
        wrong_generation[1] = 3
        wrong_span = [*rows[0]]
        wrong_span[2] = "other"
        extra = [*rows[0]]
        extra[0] = "other"
        for candidate, state in [
            ([wrong_generation] + rows[1:], "wrong-scope"),
            ([wrong_span] + rows[1:], "wrong-scope"),
            (rows + [rows[0]], "duplicate"),
            (rows + [extra], "extra"),
            (rows[:-1], "incomplete"),
            (list(reversed(rows)), "paper-within"),
        ]:
            self.assertEqual(review(c, candidate)[0], state)
