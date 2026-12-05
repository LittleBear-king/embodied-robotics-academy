from fractions import Fraction as F
from itertools import product
import unittest
from paper_jaws import edges, certify, contact_line, Evidence


class PaperGeometry(unittest.TestCase):
    def test_named_ranges_and_edge(self):
        g, w, e = (F(58, 5), F(62, 5)), (F(39, 5), F(41, 5)), (F(-3, 5), F(4, 5))
        self.assertEqual(certify(g, w, e, F(3, 4)), Evidence(F(11, 10), F(9, 10), True))
        self.assertEqual(certify(g, w, e, F(9, 10)), Evidence(F(11, 10), F(9, 10), False))
        self.assertEqual(edges(12, 8, 3), (5, -1))
        self.assertEqual(certify(g, w, (F(-3, 5), 2)).min_right, F(-3, 10))

    def test_center_window_oracle(self):
        runs = 0
        for g, w, e, r in product(((2, 3), (3, 3), (5, 7)),
                                  ((1, 2), (2, 2), (4, 5)),
                                  ((-1, 0), (0, 0), (0, 1), (F(-1, 2), F(1, 2))),
                                  (0, F(1, 2), 1)):
            corners = list(product(g, w, e))
            theorem = all(2*abs(ee)+ww+2*r < gg for gg, ww, ee in corners)
            got = certify(g, w, e, r)
            self.assertEqual(got.proved, theorem)
            for gg, ww, ee in corners:
                a, b = edges(gg, ww, ee)
                self.assertEqual(a+b, gg-ww)
                self.assertEqual(edges(gg, ww, -ee), (b, a))
                self.assertLessEqual(got.min_left, a)
                self.assertLessEqual(got.min_right, b)
            runs += 1
        self.assertEqual(runs, 108)

    def test_first_contact_by_independent_edge_pinning(self):
        for w, e in product((1, 2, F(7, 2)), (-2, F(-1, 2), 0, F(1, 2), 2)):
            g, s = contact_line(w, e)
            a, b = edges(g, w, e)
            self.assertEqual(min(a, b), 0)
            self.assertEqual(s, "both" if a == b else "right" if a > b else "left")
            self.assertGreater(min(edges(g+F(1, 4), w, e)), 0)
            self.assertLess(min(edges(g-F(1, 4), w, e)), 0)

    def test_invalid(self):
        for args in (((2, 1), (1, 2), (0, 1)), ((0, 1), (1, 2), (0, 1)),
                     ((3, 4), (-1, 2), (0, 1)), ((3, 4), (1, 2), (True, 1))):
            with self.assertRaises(ValueError):
                certify(*args)
        with self.assertRaises(ValueError):
            certify((2, 3), (1, 2), (0, 0), -1)
        with self.assertRaises(ValueError):
            edges(3., 1, 0)
