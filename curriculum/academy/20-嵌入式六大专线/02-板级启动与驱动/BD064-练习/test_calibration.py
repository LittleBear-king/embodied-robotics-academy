from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from calibration import Witness, Fit, identify, invert, residual


class TwoPoints(TestCase):
    def test_independent_line_grid(self):
        for slope, offset, start, distance in product((F(1, 2), 1, 2), range(-2, 3),
                                                       range(-2, 3), range(1, 4)):
            stop = start + distance
            truth = [(x, slope*x + offset) for x in range(start, stop+1)]
            one = Witness("Q", *truth[0])
            two = Witness("Q", *truth[-1])
            got = identify("Q", two, one)
            self.assertEqual(got, Fit("Q", F(slope), F(offset), (F(start), F(stop))))
            for x, raw in truth:
                self.assertEqual(invert("Q", got, raw), F(x))
                self.assertEqual(residual("Q", got, Witness("Q", x, raw)), 0)

    def test_anchors_do_not_prove_linearity(self):
        f = identify("Q", Witness("Q", 1, 4), Witness("Q", 5, 10))
        self.assertEqual(f.slope, F(3, 2))
        self.assertEqual(f.offset, F(5, 2))
        self.assertEqual(residual("Q", f, Witness("Q", 3, 8)), 1)
        self.assertEqual(invert("Q", f, 8), F(11, 3))

    def test_invalid_bounds_and_missing_scope(self):
        a, b = Witness("Q", 1, 7), Witness("Q", 4, 10)
        f = identify("Q", a, b)
        self.assertIsNone(identify("Q", a, Witness("R", 4, 10)))
        self.assertIsNone(identify("Q", a, Witness("Q", 1, 8)))
        self.assertIsNone(identify("Q", a, Witness("Q", 4, 7)))
        self.assertIsNone(identify("Q", a, Witness("Q", 4, 6)))
        self.assertIsNone(invert("Q", f, 11))
        self.assertIsNone(residual("Q", f, Witness("R", 2, 8)))

    def test_exact_input_only(self):
        with self.assertRaises(ValueError):
            Witness("Q", True, 2)
        with self.assertRaises(ValueError):
            Witness("Q", 0, 1.5)
