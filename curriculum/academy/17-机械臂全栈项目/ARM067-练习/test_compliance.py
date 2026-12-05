from fractions import Fraction as F
from itertools import product
import unittest
from paper_compliance import floating, requested, FloatShare, Request


class PaperCompliance(unittest.TestCase):
    def test_named_cards(self):
        self.assertEqual(floating(2, 6, 1, 1), FloatShare(F(3, 4), F(3, 2), 0, "interior"))
        self.assertEqual(floating(2, 6, 1, F(4, 3)), FloatShare(1, 2, 0, "touch"))
        self.assertEqual(floating(2, 6, 1, 2), FloatShare(1, 6, 4, "blocked"))

    def test_independent_energy_and_constraint(self):
        n = 0
        for k, w, l, d in product((F(1, 2), 1, 2, 4), (1, 2, 6),
                                  (0, F(1, 2), 1, 3), (0, 1, F(4, 3), 2, 4)):
            out = floating(k, w, l, d)
            q = out.travel
            self.assertTrue(0 <= q <= l)
            # Expand the difference U(q+h)-U(q) and check each endpoint,
            # then verify the derivative conditions for all feasible h.
            derivative = k*q + w*(q-d)
            for p in (-l, 0, l):
                p = F(p)
                old = (k*q*q+w*(d-q)**2)/2
                new = (k*p*p+w*(d-p)**2)/2
                self.assertEqual(new-old, (k+w)*(p-q)**2/2+derivative*(p-q))
                self.assertGreaterEqual(new, old)
            if q < l:
                self.assertEqual(derivative, 0)
                self.assertEqual(out.status, "interior")
            else:
                self.assertLessEqual(derivative, 0)
                self.assertEqual(out.status, "touch" if derivative == 0 else "blocked")
            self.assertEqual(out.stop_load, -derivative)
            self.assertEqual(out.wall_load-out.stop_load, k*q)
            n += 1
        self.assertEqual(n, 240)

    def test_request_intersection(self):
        for g, u, d in product((1, 2, 5), (0, 1, 4), (0, 1, 3, 4, 5)):
            possible_outputs = (0, u)
            r = requested(g, u, d)
            if not possible_outputs[0] <= d <= possible_outputs[1]:
                self.assertEqual(r, Request("no_static_solution", None))
                continue
            self.assertEqual(min(u, g*r.minimum_error), d)
            later = min(u, g*(r.minimum_error+F(1, 2)))
            self.assertEqual(r.status, "edge_ray" if later == d else "unique")

    def test_invalid_domains(self):
        for args in ((0, 1, 1, 1), (1, 0, 1, 1), (1, 1, -1, 1),
                     (1, 1, 1, -1), (True, 1, 1, 1), (1, 1, 1, 1.5)):
            with self.assertRaises(ValueError):
                floating(*args)
        for args in ((0, 1, 1), (1, -1, 1), (1, 1, -1)):
            with self.assertRaises(ValueError):
                requested(*args)
