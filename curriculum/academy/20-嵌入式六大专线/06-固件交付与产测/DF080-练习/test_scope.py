from itertools import permutations, product
import unittest

from scope import Row, Alternative, classify, review_table

S = "fixture-rev-two"
O = "fixture-other"


class ScopeTests(unittest.TestCase):
    def test_case_table(self):
        rows = (
            Row("a", (Alternative(S, (10, 12)),), True),
            Row("b", (Alternative(S, (19, 20)),), False),
            Row("c", (Alternative(S, (20, 21)),), False),
            Row("d", (Alternative(None, (13, 15)),), False),
            Row("e", (Alternative(O, None),), True),
            Row("f", (Alternative(S, (20, 22)), Alternative(O, (13, 15))), False),
        )
        expected = (
            ("a", "in_scope", True), ("b", "possible_scope", False),
            ("c", "out_of_scope", False), ("d", "possible_scope", False),
            ("e", "out_of_scope", True), ("f", "out_of_scope", False),
        )
        for source in permutations(rows):
            self.assertEqual(review_table(source, S, (10, 20)), expected)

    def test_missing_not_zero_and_no_automatic_release(self):
        self.assertEqual(classify((Alternative(None, None),), S, (10, 20)),
                         "possible_scope")
        self.assertEqual(classify((Alternative(S, None),), S, (10, 20)),
                         "possible_scope")
        self.assertEqual(classify((Alternative(None, (20, 21)),), S, (10, 20)),
                         "out_of_scope")

    def test_partial_scope_can_be_resolved_either_way(self):
        base, after_in, after_out = (
            (Alternative(S, (19, 20)),),
            (Alternative(S, (19, 19)),),
            (Alternative(S, (20, 20)),),
        )
        got = tuple(classify(a, S, (10, 20)) for a in (base, after_in, after_out))
        self.assertEqual(got, ("possible_scope", "in_scope", "out_of_scope"))

    def test_reject_impossible_or_ambiguous_input(self):
        for alternatives, scope in [
            ((), (1, 2)),
            ((Alternative(S, (3, 2)),), (1, 2)),
            ((Alternative(S, (True, 2)),), (1, 2)),
            ((Alternative(S, (0, 1)),), (1, 1)),
            ((Alternative("", (0, 1)),), (1, 2)),
        ]:
            with self.subTest(alternatives=alternatives, scope=scope), self.assertRaises(ValueError):
                classify(alternatives, S, scope)
        row = Row("a", (Alternative(S, (10, 12)),), True)
        with self.assertRaises(ValueError):
            review_table((row, row), S, (10, 20))

    def test_independent_finite_worlds(self):
        choices = tuple(Alternative(p, (lo, hi)) for p in (S, O, None)
                        for lo in range(3) for hi in range(lo, 3))
        count = 0
        for a, b, left, right in product(choices, choices, range(3), range(1, 4)):
            if left >= right:
                continue
            worlds = []
            for item in (a, b):
                lo, hi = item.ticks
                paths = (S, O) if item.path is None else (item.path,)
                worlds.extend(p == S and t in range(left, right)
                              for p, t in product(paths, range(lo, hi + 1)))
            target = ("in_scope" if all(worlds) else
                      "possible_scope" if any(worlds) else "out_of_scope")
            self.assertEqual(classify((a, b), S, (left, right)), target)
            count += 1
        self.assertEqual(count, 1944)


if __name__ == "__main__":
    unittest.main(verbosity=2)
