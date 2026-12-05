from fractions import Fraction as F
from itertools import product
import unittest
from paper_pad import indentation, area_squared_at_load, PaperPad


class PaperPadVerification(unittest.TestCase):
    def test_frozen_comparisons(self):
        self.assertEqual(indentation(2, 1, 1, F(1, 2)), PaperPad(4, 2, 2, F(2, 3)))
        self.assertEqual(indentation(2, 4, 1, F(1, 2)), PaperPad(4, 8, F(7, 2), F(8, 3)))
        self.assertEqual(area_squared_at_load(2, 1, 8), 64)
        self.assertEqual(area_squared_at_load(2, 4, 8), 16)

    def test_independent_equal_area_integration(self):
        runs = 0
        for r, k, d, threshold in product((F(1, 2), 1, 2, 3), (F(1, 2), 1, 2, 4),
                                          (0, F(1, 3), F(1, 2), 1, 2),
                                          (0, F(1, 4), F(1, 2), 1, 4)):
            value = indentation(r, k, d, threshold)
            ds = F(2*r*d, 6)
            total = F(0)
            visible = F(0)
            energy = F(0)
            for j in range(6):
                # Radius-squared intervals each have the same normalised area.
                a, b = j*ds, (j+1)*ds
                f0, f1 = k*(d-a/(2*r)), k*(d-b/(2*r))
                total += ds*(f1+f0)/2
                energy += ds*(f0*f0+(f0+f1)**2+f1*f1)/(12*k)
                if threshold <= f1:
                    visible += ds
                elif f1 < threshold < f0:
                    visible += ds*(f0-threshold)/(f0-f1)
            self.assertEqual((value.load, value.visible, value.energy),
                             (total, visible, energy))
            self.assertEqual(area_squared_at_load(r, k, total), value.area**2)
            runs += 1
        self.assertEqual(runs, 400)

    def test_visibility_edges_and_shape(self):
        self.assertEqual(indentation(1, 2, 0).visible, 0)
        self.assertEqual(indentation(1, 2, 1, 2).visible, 0)
        self.assertEqual(indentation(1, 2, 1, 3).visible, 0)
        self.assertEqual(indentation(1, 2, 1, 0).visible, 2)
        self.assertEqual(indentation(1, 2, 2, 0).load, 4*indentation(1, 2, 1, 0).load)

    def test_domain(self):
        for args in ((0, 1, 1), (1, 0, 1), (1, 1, -1),
                     (1, True, 1), (1, 1., 1), (1, 1, 1, -1)):
            with self.assertRaises(ValueError):
                indentation(*args)
        with self.assertRaises(ValueError):
            area_squared_at_load(1, 1, -1)
