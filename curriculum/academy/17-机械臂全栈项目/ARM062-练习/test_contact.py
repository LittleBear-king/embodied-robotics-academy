from fractions import Fraction as Q
from itertools import product
import unittest
from paper_contact import Evidence, classify


def independently_check(a, e, p, n, ml, mr):
    c1, c2 = n*ml, n*mr
    # Restrict left tangential force by each cone and by f_right=p-f_left.
    lo, hi = max(-c1, p-c2), min(c1, p+c2)
    if lo > hi:
        return "not_static"
    # Torque about origin is a*(p-2*f_left), monotone on this whole slice.
    torque_needed = e*p
    lower, upper = a*(p-2*hi), a*(p-2*lo)
    if not lower <= torque_needed <= upper:
        return "not_static"
    if lower < torque_needed < upper:
        return "strict"
    return "edge"


class ForceBalance(unittest.TestCase):
    def test_named_cards(self):
        self.assertEqual(classify(2, 0, 6, 10, Q(2, 5), Q(2, 5)),
                         Evidence(3, 3, 1, 1, "strict"))
        self.assertEqual(classify(2, 0, 6, 10, Q(1, 5), Q(1, 5)).status, "not_static")
        self.assertEqual(classify(2, 0, 6, 10, Q(3, 10), Q(3, 10)).status, "edge")
        self.assertEqual(classify(2, 1, 6, 10, Q(2, 5), Q(2, 5)).required_right, Q(9, 2))
        self.assertEqual(classify(2, 1, 6, 10, Q(2, 5), Q(2, 5)).status, "not_static")

    def test_independent_torque_range(self):
        runs = 0
        for a, k, p, n, ml, mr in product((1, 2, Q(7, 3)), (-2, -1, 0, 1, 2),
                                           (0, 1, 3, 6), (0, 1, 10),
                                           (0, Q(1, 5), Q(2, 5), 1),
                                           (0, Q(1, 5), Q(2, 5), 1)):
            e = Q(k, 2)*a
            r = classify(a, e, p, n, ml, mr)
            self.assertEqual(r.status, independently_check(a, e, p, n, ml, mr))
            self.assertEqual((a+e)*r.required_left, (a-e)*r.required_right)
            self.assertEqual(r.required_left + r.required_right, p)
            self.assertEqual(classify(a, -e, p, n, mr, ml),
                             Evidence(r.required_right, r.required_left,
                                      r.remaining_right, r.remaining_left, r.status))
            runs += 1
        self.assertEqual(runs, 2880)

    def test_boundary_zero(self):
        self.assertEqual(classify(1, 0, 0, 0, 1, 1).status, "edge")
        self.assertEqual(classify(1, 0, 1, 0, 1, 1).status, "not_static")
        self.assertEqual(classify(1, 1, 2, 5, 1, Q(2, 5)).status, "edge")
        self.assertEqual(classify(1, 1, 2, 5, 1, Q(1, 2)).status, "strict")

    def test_invalid(self):
        for vals in ((0, 0, 1, 1, 1, 1), (1, 2, 1, 1, 1, 1),
                     (1, 0, -1, 1, 1, 1), (1, 0, 1, -1, 1, 1),
                     (1, 0, 1, 1, True, 1), (1, 0, 1, 1, .25, 1)):
            with self.assertRaises(ValueError):
                classify(*vals)
