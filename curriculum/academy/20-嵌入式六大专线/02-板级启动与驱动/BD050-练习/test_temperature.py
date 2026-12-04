from fractions import Fraction
from itertools import product
from unittest import TestCase

from temperature import Card, Outcome, convert, assess, exact_sample


class PaperTemperature(TestCase):
    def test_exhaustive_signed_values(self):
        for signed in range(-128, 128):
            symbols = format(signed & 255, "02x")
            h, l = (int(x, 16) for x in symbols)
            self.assertEqual(convert(h, l), Fraction(signed * 125, 2))

    def test_key_boundaries_and_symmetric_rounding(self):
        expected = [(8, 0, -8000, -8000), (15, 15, -Fraction(125, 2), -63),
                    (0, 0, 0, 0), (0, 1, Fraction(125, 2), 63),
                    (7, 15, Fraction(15875, 2), 7938)]
        for h, l, exact, rounded in expected:
            self.assertEqual(exact_sample(h, l), Outcome("sample", exact, rounded))

    def test_evidence_grid(self):
        for identity, delivered, same_gen, fresh in product((False, True), repeat=4):
            card = Card(identity, delivered, (0, 1), ("E1", "E1" if same_gen else "E2"), fresh)
            wanted = ["identity-unproved"] * 8 + ["incomplete"] * 4 + ["snapshot-unproved"] * 2 + ["age-unproved", "sample"]
            idx = 8*identity + 4*delivered + 2*same_gen + fresh
            result = assess(card)
            self.assertEqual(result.state, wanted[idx])
            if idx != 15:
                self.assertIsNone(result.exact)
                self.assertIsNone(result.rounded)

    def test_no_zero_coercion_or_swapped_part(self):
        for roles, keys in [((0,), ("E",)), ((0, 0), ("E", None)), ((0, 16), ("E", "E"))]:
            rec = Card(True, True, roles, keys, True)
            self.assertNotEqual(assess(rec).state, "sample")
        self.assertNotEqual(convert(0, 1), convert(1, 0))
        self.assertEqual(assess(Card(True, True, (0, 0), ("E", "E"), True)).rounded, 0)
