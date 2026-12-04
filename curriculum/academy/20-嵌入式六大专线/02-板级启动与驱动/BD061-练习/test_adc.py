from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from adc import PaperRange, Reading, encode, bin_for


class PaperAdc(TestCase):
    def test_independent_membership_grid(self):
        for bits, lower, span, sample in product(range(1, 5), (-3, 0, 2), (2, 4), range(-16, 29)):
            view = PaperRange(bits, lower, lower+span)
            val = F(sample, 4)
            possible = [i for i in range(2**bits)
                        if F(lower) + F(i*span, 2**bits) <= val
                        < F(lower) + F((i+1)*span, 2**bits)]
            expected = (Reading("within", possible[0]) if possible else
                        Reading("below" if val < lower else "above-or-edge"))
            self.assertEqual(encode(view, val, True), expected)

    def test_edges_are_not_safe_rail_tests(self):
        view = PaperRange(3, -2, 2)
        self.assertEqual(encode(view, -2, True), Reading("within", 0))
        self.assertEqual(encode(view, F(3, 2), True), Reading("within", 7))
        self.assertEqual(encode(view, 2, True), Reading("above-or-edge"))
        self.assertEqual(encode(view, -2, None), Reading("unproved"))
        self.assertEqual(encode(view, F(-9, 4), True), Reading("below"))

    def test_inverse_window_is_not_point(self):
        view = PaperRange(2, 1, 3)
        expected = [(F(1)+F(i, 2), F(1)+F(i+1, 2)) for i in range(4)]
        self.assertEqual([bin_for(view, i) for i in range(4)], expected)
        for i, (lo, hi) in enumerate(expected):
            self.assertEqual(encode(view, lo, True), Reading("within", i))
            self.assertNotEqual(encode(view, hi, True), Reading("within", i))

    def test_bad_inputs(self):
        for args in [(0, 0, 1), (True, 0, 1), (2, 3, 2), (3, 0.0, 1)]:
            with self.assertRaises(ValueError):
                PaperRange(*args)
        with self.assertRaises(ValueError):
            bin_for(PaperRange(2, 0, 1), 4)
