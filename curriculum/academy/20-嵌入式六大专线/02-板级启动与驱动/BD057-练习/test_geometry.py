from itertools import product
from unittest import TestCase

from geometry import Ledger, check


class GeometryTest(TestCase):
    def test_independent_cell_sets(self):
        for size, start, count, action in product((2, 3, 4), range(12), range(7), ("mark", "clear")):
            rule = Ledger(0, 12, size, 6)
            if count == 0:
                expected = "invalid"
            elif start + count > 12:
                expected = "outside"
            else:
                cells = set(range(start, start + count))
                if action == "mark":
                    pages = [{i for i in range(j, min(j+size, 12))}
                             for j in range(0, 12, size)]
                    expected = "fits" if any(cells <= page for page in pages) else "crosses"
                else:
                    tiles = set()
                    for j in (0, 6):
                        block = set(range(j, j+6))
                        if block <= cells:
                            tiles |= block
                    expected = "fits" if tiles == cells else "unaligned"
            self.assertEqual(check(rule, start, count, action), expected)

    def test_nonzero_region_does_not_move_origin(self):
        g = Ledger(3, 15, 4, 6)
        self.assertEqual(check(g, 3, 2, "mark"), "crosses")
        self.assertEqual(check(g, 4, 4, "mark"), "fits")
        self.assertEqual(check(g, 3, 6, "clear"), "unaligned")
        self.assertEqual(check(g, 6, 6, "clear"), "fits")
        self.assertEqual(check(g, 12, 6, "clear"), "outside")

    def test_missing_is_not_implicit_smallest_size(self):
        self.assertEqual(check(Ledger(0, 12, None, 6), 3, 1, "mark"), "unproved")
        self.assertEqual(check(Ledger(0, 12, 3, None), 0, 6, "clear"), "unproved")
        self.assertEqual(check(Ledger(0, 12, None, None), 11, 2, "mark"), "outside")

    def test_reject_bad_type_or_empty(self):
        for start, count, action in [(0, 0, "mark"), (True, 1, "mark"), (0, 1, "other")]:
            self.assertEqual(check(Ledger(0, 12, 3, 6), start, count, action), "invalid")
        with self.assertRaises(ValueError):
            Ledger(2, 1, 3, 6)
