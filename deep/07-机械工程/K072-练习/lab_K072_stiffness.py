"""Exact numerical stiffness illustration on fictional load/deflection only."""
from fractions import Fraction as F
import unittest


def audit(rows):
    pts = [(F(load), F(displacement)) for load, displacement in rows]
    if len(pts) < 3 or any(f2 <= f1 for (f1, _), (f2, _) in zip(pts, pts[1:])):
        raise ValueError("must be strictly increasing fictional loads")
    n = len(pts)
    center_f = sum(f for f, _ in pts)/n
    center_x = sum(x for _, x in pts)/n
    compliance = (sum((f-center_f)*(x-center_x) for f, x in pts)
                  / sum((f-center_f)**2 for f, _ in pts))
    intercept = center_x - compliance*center_f
    slopes = tuple((x2-x1)/(f2-f1) for (f1, x1), (f2, x2) in zip(pts, pts[1:]))
    residuals = tuple(x-intercept-compliance*f for f, x in pts)
    return intercept, compliance, slopes, residuals


class Tests(unittest.TestCase):
    def test_offset_and_exact_linear(self):
        self.assertEqual(audit([(0, 1), (2, 2), (4, 3)]),
                         (F(1), F(1, 2), (F(1, 2), F(1, 2)), (0, 0, 0)))

    def test_piecewise_exceeds_first_window(self):
        points = [(0, 1), (2, 2), (4, 3), (6, 5), (8, 7)]
        self.assertEqual(audit(points),
                         (F(3, 5), F(3, 4), (F(1, 2), F(1, 2), F(1), F(1)),
                          (F(2, 5), F(-1, 10), F(-3, 5), F(-1, 10), F(2, 5))))

    def test_translation_of_displacement(self):
        original = audit([(0, 1), (2, 2), (4, 3)])
        other = audit([(0, 8), (2, 9), (4, 10)])
        self.assertEqual(other, (original[0]+7, *original[1:]))

    def test_duplicate_or_mixed_unloading_rejected(self):
        for pts in [[(0, 1), (2, 2), (2, 3)], [(0, 1), (4, 3), (2, 2)]]:
            with self.assertRaises(ValueError):
                audit(pts)

    def test_flat_not_a_finite_reciprocal(self):
        _, compliance, _, _ = audit([(0, 1), (2, 1), (4, 1)])
        self.assertEqual(compliance, 0)
        with self.assertRaises(ZeroDivisionError):
            1/compliance


if __name__ == "__main__":
    unittest.main(verbosity=2)
