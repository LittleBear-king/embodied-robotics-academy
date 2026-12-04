from itertools import combinations_with_replacement, product
from unittest import TestCase

from finish import Stamp, verdict


class TailProof(TestCase):
    def test_independent_closed_grid(self):
        windows = list(combinations_with_replacement(range(4), 2))
        for (a, b), (c, d), limit in product(windows, windows, range(4)):
            bus = Stamp("Q", a, b)
            moved = Stamp("Q", c, d)
            orders = [x <= y for x, y in product(range(c, d+1), range(a, b+1))]
            outcomes = [y <= limit for y in range(a, b+1)]
            if not any(orders):
                expected = "conflict"
            elif not any(outcomes):
                expected = "late"
            elif all(orders) and all(outcomes):
                expected = "closed"
            else:
                expected = "unresolved"
            self.assertEqual(verdict("Q", moved, bus, limit), expected)

    def test_last_bit_reversal_and_missing_roles(self):
        moved = Stamp("Q", 3, 3)
        self.assertEqual(verdict("Q", moved, None, 5), "unresolved")
        self.assertEqual(verdict("Q", moved, Stamp("Q", 6, 6), 5), "late")
        self.assertEqual(verdict("Q", moved, Stamp("Q", 5, 5), 5), "closed")
        self.assertEqual(verdict("Q", None, Stamp("Q", 5, 5), 5), "unresolved")

    def test_clock_era_and_owner(self):
        self.assertEqual(verdict("Q", Stamp("Q", 2, 2), Stamp("R", 3, 3), 5), "unresolved")
        self.assertEqual(verdict("Q", Stamp("Q", 5, 5), Stamp("Q", 2, 3), 6), "conflict")
        self.assertEqual(verdict("Q", Stamp("Q", 2, 5), Stamp("Q", 4, 6), 7), "unresolved")

    def test_bad_cells(self):
        for args in [("", 1, 2), ("Q", 3, 1), ("Q", 0, True)]:
            with self.assertRaises(ValueError):
                Stamp(*args)
        with self.assertRaises(ValueError):
            verdict("Q", None, None, -1)
