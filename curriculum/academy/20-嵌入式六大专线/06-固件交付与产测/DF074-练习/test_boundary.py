import unittest
from itertools import product

from boundary import classify, tally


class DecisionTests(unittest.TestCase):
    def test_boundaries(self):
        examples = [
            ((20, 80, 20, 80), "pass"),
            ((20, 80, 19, 20), "review"),
            ((20, 80, 80, 81), "review"),
            ((20, 80, 81, 90), "fail"),
            ((20, 80, 10, 19), "fail"),
            ((20, 80, 10, 90), "review"),
            ((20, 80, 80, 80), "pass"),
            ((50, 50, 50, 50), "pass"),
        ]
        for args, expected in examples:
            with self.subTest(args=args):
                self.assertEqual(classify(*args), expected)

    def test_input_identity_contract(self):
        for args in [
            (0, 5, 2, 3, False),
            (5, 0, 2, 3),
            (0, 5, 3, 2),
            (0, 5, None, 3),
            (0, 5, True, 2),
        ]:
            with self.subTest(args=args):
                self.assertEqual(classify(*args), "invalid")

    def test_independent_enumeration(self):
        count = 0
        for low, high, lo, hi in product(range(-3, 4), repeat=4):
            if low > high or lo > hi:
                continue
            possible = set(range(lo, hi + 1))
            accepted = set(range(low, high + 1))
            matches = len(possible.intersection(accepted))
            outcome = ("pass" if matches == len(possible) else
                       "fail" if matches == 0 else "review")
            self.assertEqual(classify(low, high, lo, hi), outcome)
            count += 1
        self.assertEqual(count, 784)

    def test_aligned_accounting(self):
        states = {"a": "pass", "b": "fail", "c": "review", "d": "invalid"}
        self.assertEqual(tally(("a", "b", "c", "d", "e"), states),
                         (5, 1, 1, 1, 1, 1))
        self.assertEqual(tally((), {}), (0, 0, 0, 0, 0, 0))

    def test_invalid_plan(self):
        for plan, rows in [
            (("a", "a"), {"a": "pass"}),
            (("a",), {"a": "pass", "b": "fail"}),
            (("a",), {"a": "approved_review"}),
            (("a",), {"a": "missing"}),
        ]:
            with self.subTest(plan=plan, rows=rows), self.assertRaises(ValueError):
                tally(plan, rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
