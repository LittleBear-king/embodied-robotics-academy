"""Exact offline gears. Synthetic teeth count only; no profile or rating."""
from fractions import Fraction as Q
from math import prod
import unittest


def route(meshes, omega_in, torque_in, efficiencies):
    if len(meshes) != len(efficiencies) or not meshes:
        raise ValueError("missing stage")
    trace = []
    w, t = Q(omega_in), Q(torque_in)
    for (driver, driven, sense), eta in zip(meshes, efficiencies):
        if not all(isinstance(n, int) and n > 0 for n in (driver, driven)):
            raise ValueError("invalid tooth count")
        if sense not in (-1, 1) or not 0 < eta <= 1:
            raise ValueError("inconsistent transmission convention")
        r = sense * Q(driver, driven)
        w, t = w * r, t * eta / r
        trace.append((w, t, w * t))
    return tuple(trace)


TWO = ((18, 54, -1), (20, 40, -1))


class Tests(unittest.TestCase):
    def test_intermediate_and_final(self):
        self.assertEqual(route(TWO, 60, Q(1, 5), (1, 1)),
                         ((-20, Q(-3, 5), 12), (10, Q(6, 5), 12)))

    def test_ratio_reciprocal_error(self):
        observed = route(TWO, 60, Q(1, 5), (1, 1))
        for ((n1, n2, _), (out, _, _)), entered in zip(zip(TWO, observed), (60, -20)):
            self.assertEqual(entered * n1 + out * n2, 0)
        self.assertNotEqual(60 * 18 - 180 * 54, 0)

    def test_efficiency(self):
        etas = (Q(9, 10), Q(4, 5))
        self.assertEqual(route(TWO, 60, Q(1, 5), etas),
                         ((-20, Q(-27, 50), Q(54, 5)), (10, Q(108, 125), Q(216, 25))))
        self.assertEqual(12 * (1 - prod(etas)), Q(84, 25))

    def test_idler(self):
        for idler in (24, 36):
            self.assertEqual(route(((18, idler, -1), (idler, 54, -1)), 60, Q(1, 5), (1, 1))[-1],
                             (20, Q(3, 5), 12))

    def test_toy_internal_sign_and_reverse(self):
        mix = (TWO[0], (20, 40, 1))
        self.assertEqual(route(mix, -60, Q(-1, 5), (1, 1))[-1], (10, Q(6, 5), 12))

    def test_contact_force_witness(self):
        driver, driven, shared = Q(9, 1000), Q(27, 1000), Q(200, 9)
        self.assertEqual(driver * shared, Q(1, 5))
        self.assertEqual(driven * shared, Q(3, 5))

    def test_failures(self):
        for m, e in ((TWO, (1, Q(11, 10))), (TWO, (1,)),
                     (((0, 20, -1),), (1,)), (((18, 20, 0),), (1,))):
            with self.assertRaises(ValueError):
                route(m, 60, 1, e)


if __name__ == "__main__":
    unittest.main(verbosity=2)
