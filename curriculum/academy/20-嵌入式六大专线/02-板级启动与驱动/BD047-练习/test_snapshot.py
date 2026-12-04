from itertools import permutations, product
from unittest import TestCase

from snapshot import Part, audit, replay


class SnapshotTest(TestCase):
    def test_independent_orders(self):
        for order, locked in product(permutations("HLU"), (False, True)):
            pieces = replay(order, locked)
            sequence = tuple(order.index(x) for x in "HL")
            expected = ((1, 1) if order[0] == "U" else (0, 0)) if locked else tuple(
                int(point > order.index("U")) for point in sequence)
            self.assertEqual(tuple(p.generation for p in pieces), expected)
            status, value = audit(pieces)
            self.assertEqual(status, "coherent" if expected[0] == expected[1] else "torn")
            self.assertEqual(value, (19, 20)[expected[0]] if expected[0] == expected[1] else None)

    def test_mixture_can_look_like_another_clean_value(self):
        old_hi, new_lo = replay("HUL", False)
        self.assertEqual(10 * old_hi.digit + new_lo.digit, 10)
        self.assertEqual(audit((old_hi, new_lo)), ("torn", None))
        older = (Part("A", "Q", 8, "H", 1), Part("A", "Q", 8, "L", 0))
        self.assertEqual(audit(older), ("coherent", 10))

    def test_refuse_mismatched_scope_and_missing_generation(self):
        high = Part("A", "Q", 1, "H", 2)
        for stream, era, generation in [("B", "Q", 1), ("A", "R", 1), ("A", "Q", None)]:
            self.assertEqual(audit((high, Part(stream, era, generation, "L", 0))),
                             ("unresolved", None))
        self.assertEqual(audit((high,)), ("unresolved", None))
        self.assertEqual(audit((high, high)), ("unresolved", None))

    def test_order_not_encoding_and_invalid_digits(self):
        hi, lo = replay("LUH", True)
        self.assertEqual(audit((lo, hi)), ("coherent", 19))
        with self.assertRaises(ValueError):
            Part("A", "Q", 0, "L", 10)
        with self.assertRaises(ValueError):
            replay("HHL", True)
