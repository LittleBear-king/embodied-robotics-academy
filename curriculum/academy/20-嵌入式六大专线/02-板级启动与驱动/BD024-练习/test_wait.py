import itertools
import unittest

from wait import conclude


class BudgetReview(unittest.TestCase):
    def test_grid(self):
        for primary, backup in itertools.product((None, *range(10)), repeat=2):
            cards = [("r", mode, i) for mode, i in (("primary", primary), ("backup", backup)) if i is not None]
            timeline = [("unproven", 7)]
            timeline.extend(("primary", tick) for tick in range(5)
                            if ("r", "primary", tick) in cards)
            timeline.extend(("limited", tick) for tick in range(5, 8)
                            if ("r", "backup", tick) in cards)
            expected = min(timeline, key=lambda row: (row[1], row[0] == "unproven"))
            self.assertEqual(conclude("r", cards), expected)

    def test_boundaries(self):
        self.assertEqual(conclude("r", (("r", "primary", 4),)), ("primary", 4))
        self.assertEqual(conclude("r", (("r", "backup", 4),)), ("unproven", 7))
        self.assertEqual(conclude("r", (("r", "backup", 7),)), ("limited", 7))
        self.assertEqual(conclude("r", (("r", "backup", 8),)), ("unproven", 7))

    def test_scope_permutations(self):
        rows = (("r", "primary", 5), ("r", "backup", 6), ("old", "primary", 0), ("r", "backup", 7))
        for order in itertools.permutations(rows):
            self.assertEqual(conclude("r", (*order, order[0])), ("limited", 6))
        self.assertEqual(conclude("r", (*rows, ("r", "primary", 1))), ("primary", 1))

    def test_bad_record(self):
        for entry in (("r", "observed-clock-like", 4), ("r", "primary", -1), ("r", "primary", True)):
            with self.assertRaises(ValueError):
                conclude("r", [entry])


if __name__ == "__main__":
    unittest.main()
