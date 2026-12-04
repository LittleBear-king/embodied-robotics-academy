from fractions import Fraction as F
from itertools import product
import unittest

from measurement import sums_of_squares, risk

BASE = (((39, 41), (41, 43)), ((59, 61), (61, 63)))
CROSS = (((39, 41), (41, 43)), ((61, 63), (59, 61)))


class StudyTests(unittest.TestCase):
    def test_additive_and_interaction(self):
        self.assertEqual(sums_of_squares(BASE), (800, 8, 0, 8, 816))
        self.assertEqual(sums_of_squares(CROSS), (800, 0, 8, 8, 816))

    def test_bad_inputs(self):
        for bad in ((), (((1, 2), (3, 4)),), (((1, 2), (3, 4)), ((5, 6),)),
                    (((1, 2), (3, 4)), ((5, 6), (7, True)))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sums_of_squares(bad)
        for given in ((0, 0, 0, ()), (1, 0, 0, (0, True))):
            with self.subTest(given=given), self.assertRaises(ValueError):
                risk(*given)

    def test_independent_ss_contrasts(self):
        for flat in product((-1, 0, 1), repeat=8):
            a, b, c, d, e, f, g, h = flat
            cube = (((a, b), (c, d)), ((e, f), (g, h)))
            p = F((a+b+c+d-e-f-g-h)**2, 8)
            s = F((a+b+e+f-c-d-g-h)**2, 8)
            i = F((a+b+g+h-c-d-e-f)**2, 8)
            r = F((a-b)**2+(c-d)**2+(e-f)**2+(g-h)**2, 2)
            total = F(8*sum(x*x for x in flat)-sum(flat)**2, 8)
            self.assertEqual(sums_of_squares(cube), (p, s, i, r, total))
            self.assertEqual(p+s+i+r, total)

    def test_table(self):
        error = (-2, -1, 0, 1, 2)
        self.assertEqual(risk(79, 80, 0, error), (1, 5, "false_reject"))
        self.assertEqual(risk(79, 80, 2, error), (3, 5, "false_reject"))
        self.assertEqual(risk(81, 80, 0, error), (2, 5, "false_accept"))
        self.assertEqual(risk(81, 80, 2, error), (0, 5, "false_accept"))

    def test_independent_risk(self):
        for truth, limit, offset, x, y in product(range(-2, 3), repeat=5):
            shifted_limit = limit - truth - offset
            hi = int(x > shifted_limit) + int(y > shifted_limit)
            expected = ((hi, 2, "false_reject") if truth <= limit
                        else (2-hi, 2, "false_accept"))
            self.assertEqual(risk(truth, limit, offset, (x, y)), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
