from itertools import permutations, product
import unittest
from exercise import Record, evaluate

def pair(source="observer", interval=(7, 9), sample="neutral"):
    return [
        Record("a", "d1", "fault", "detector", 1, 2, "bad"),
        Record("b", "d1", "receipt", "maintainer", 3, 6, "accepted"),
        Record("c", "d1", "pose", source, *interval, sample),
    ]

class Tabletop(unittest.TestCase):
    def test_subsets(self):
        expectations = ("incomplete",) * 7 + ("review",)
        for i in range(8):
            rows = [r for j, r in enumerate(pair()) if i & (1 << j)]
            self.assertEqual(evaluate("d1", rows), expectations[i])

    def test_order_and_duplicates(self):
        for rows in permutations(pair() * 2):
            self.assertEqual(evaluate("d1", rows), "review")

    def test_closed_interval_ordering(self):
        for lo, hi in product(range(4, 10), repeat=2):
            if lo <= hi:
                want = "review" if lo in (7, 8, 9) else "incomplete"
                self.assertEqual(evaluate("d1", pair(interval=(lo, hi))), want)
            else:
                self.assertEqual(evaluate("d1", pair(interval=(lo, hi))), "conflict")

    def test_source_and_result(self):
        self.assertEqual(evaluate("d1", pair("maintainer")), "conflict")
        self.assertEqual(evaluate("d1", pair(sample="off-center")), "hold")
        self.assertEqual(evaluate("d1", pair(sample="maybe-fit")), "conflict")

    def test_other_trial_and_conflicts(self):
        rows = pair()
        stale = Record("c", "old", "pose", "observer", 7, 9, "neutral")
        self.assertEqual(evaluate("d1", [*rows[:2], stale]), "incomplete")
        self.assertEqual(evaluate("d1", [*rows, stale]), "review")
        self.assertEqual(evaluate("d1", [*rows, *pair(sample="off-center")[2:]]), "conflict")
        alternate = Record("d", "d1", "pose", "observer", 9, 9, "neutral")
        self.assertEqual(evaluate("d1", [*rows, alternate]), "conflict")
