from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest
from paper_windows import Spec, to_sheet, Sheet, Window

BASE = Spec("green", "worksheet-v1", 8, F(1, 2), F(1, 2), 12,
            6, 2, F(1, 2), F(2, 5), F(1, 2), 12)


def gap_truth(c, g):
    # Test containment in the independently narrowed interval on both sides.
    left, right = -F(g)/2+c.side_margin, F(g)/2-c.side_margin
    for e in (-c.offset_bound, c.offset_bound):
        if not left < e-F(c.width_hi)/2 or not e+F(c.width_hi)/2 < right:
            return False
    return True


def static_truth(c, n):
    # For each load offset, intersect the force intervals, then check that
    # the required moment is strictly between the achievable boundaries.
    cap_l, cap_r = n*c.mu_l, n*c.mu_r
    for e in (-c.com_bound, c.com_bound):
        p = c.load_hi
        lo, hi = max(-cap_l, p-cap_r), min(cap_l, p+cap_r)
        if not lo < hi or not c.span_half*(p-2*hi) < p*e < c.span_half*(p-2*lo):
            return False
    return True


class PaperRows(unittest.TestCase):
    def test_named_cases(self):
        self.assertEqual(to_sheet(BASE),
                         Sheet(Window(10, 12, True), Window(F(75, 8), 12, True),
                               "paper_window"))
        self.assertEqual(to_sheet(replace(BASE, mu_l=F(1, 4))).reason, "normal_empty")
        self.assertEqual(to_sheet(replace(BASE, max_normal=F(75, 8))).reason, "normal_empty")
        self.assertEqual(to_sheet(replace(BASE, width_hi=10)).reason, "gap_empty")
        self.assertEqual(to_sheet(replace(BASE, mu_l=None)).reason, "missing_evidence")
        self.assertEqual(to_sheet(replace(BASE, mu_l=0)).reason, "no_strict_bound")

    def test_independent_geometry_and_moment_corners(self):
        n = 0
        for w, e, p, x, m, z, g, cap in product(
            (6, 8, 10), (0, F(1, 2)), (0, 2, 6), (0, 1, 2),
            (F(1, 4), F(1, 2)), (F(1, 4), F(1, 2)), (8, 10, 12), (0, 4, 12)
        ):
            c = replace(BASE, width_hi=w, offset_bound=e, load_hi=p, com_bound=x,
                        mu_l=m, mu_r=z, max_gap=g, max_normal=cap)
            s = to_sheet(c)
            self.assertEqual(s.gap.nonempty, gap_truth(c, g))
            self.assertEqual(s.normal.nonempty, static_truth(c, cap))
            self.assertFalse(gap_truth(c, s.gap.left_open))
            self.assertFalse(static_truth(c, s.normal.left_open))
            if s.gap.nonempty:
                self.assertTrue(gap_truth(c, (g+s.gap.left_open)/2))
            if s.normal.nonempty:
                self.assertTrue(static_truth(c, (cap+s.normal.left_open)/2))
            n += 1
        self.assertEqual(n, 1944)

    def test_grade_priority_does_not_erase_geometry(self):
        v = to_sheet(replace(BASE, mu_l=None, width_hi=12))
        self.assertEqual((v.reason, v.gap.nonempty, v.normal),
                         ("missing_evidence", False, None))
        v = to_sheet(replace(BASE, mu_l=0, width_hi=12))
        self.assertEqual((v.reason, v.gap.nonempty, v.normal),
                         ("no_strict_bound", False, None))
        self.assertEqual(to_sheet(replace(BASE, width_hi=12, max_normal=0)).reason,
                         "both_empty")

    def test_invalid(self):
        for args in ({"mu_l": -1}, {"contract": "other"}, {"com_bound": 3},
                     {"max_gap": True}, {"load_hi": 1.5}, {"specimen": ""},
                     {"width_hi": 0}, {"span_half": 0}):
            with self.assertRaises(ValueError):
                to_sheet(replace(BASE, **args))
