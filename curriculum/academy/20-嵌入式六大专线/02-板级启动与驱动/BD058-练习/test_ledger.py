from itertools import permutations, product
from unittest import TestCase

from ledger import Event, review


class PaperLedger(TestCase):
    def test_independent_prefix_grid(self):
        for size, order in product(range(5), permutations("ABVC")):
            shown = order[:size]
            events = tuple(Event("Q", role, i) for i, role in enumerate(shown))
            matches = tuple("ABVC")[:size] == shown
            for deadline in range(4):
                expected = ("contradiction" if not matches else
                            ("awaiting" if 3 <= deadline else "timed-out-unproved") if size < 4 else
                            "accepted-in-window" if 3 <= deadline else "accepted-after-window")
                self.assertEqual(review("Q", events, deadline, 3, True), expected)

    def test_timeout_is_not_negative_result(self):
        prefix = (Event("Q", "A", 1), Event("Q", "B", 2))
        self.assertEqual(review("Q", prefix, 4, 5, True), "timed-out-unproved")
        self.assertEqual(review("Q", prefix, 4, 4, True), "awaiting")
        self.assertEqual(review("Q", prefix + (Event("Q", "V", 6), Event("Q", "C", 7)),
                                4, 7, True), "accepted-after-window")

    def test_rejection_and_bounds_do_not_forge_acceptance(self):
        only_ready = (Event("Q", "A", 1), Event("Q", "B", 2))
        self.assertEqual(review("Q", only_ready + (Event("Q", "R", 4),), 4, 5, True), "rejected")
        self.assertEqual(review("Q", only_ready + (Event("Q", "C", 4),), 4, 5, True), "contradiction")
        self.assertEqual(review("Q", only_ready + (Event("Q", "V", 9),), 4, 5, True), "contradiction")

    def test_foreign_scope_and_uncovered_history(self):
        only_admitted = (Event("Q", "A", 1), Event("R", "B", 2))
        self.assertEqual(review("Q", only_admitted, 4, 5, True), "timed-out-unproved")
        self.assertEqual(review("Q", only_admitted, 4, 5, False), "unproved")
        with self.assertRaises(ValueError):
            Event("Q", "A", True)
