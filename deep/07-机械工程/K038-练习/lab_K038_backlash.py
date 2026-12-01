"""Exact, inert entities. No positioning requests or hardware model."""
from fractions import Fraction as Q
import unittest


def play(ideal_targets, half_width, seed=Q(0)):
    if half_width < 0:
        raise ValueError("negative half width")
    out, path = seed, []
    for ideal in ideal_targets:
        out = min(max(out, ideal - half_width), ideal + half_width)
        path.append(out)
    return tuple(path)


def reflect(j_out, n):
    if j_out < 0 or n == 0:
        raise ValueError("invalid inertia or ratio")
    return Q(j_out) / (n * n)


def delivered(t, w, eta):
    if not 0 < eta <= 1 or t * w < 0:
        raise ValueError("forward power-only model")
    return eta * t * w


class Tests(unittest.TestCase):
    def setUp(self):
        self.path = (0, 1, 2, 3, 2, 1, 0, 1, 2, 3)

    def test_reversal(self):
        self.assertEqual(play(self.path, Q(1, 2)),
                         (0, Q(1,2), Q(3,2), Q(5,2), Q(5,2), Q(3,2),
                          Q(1,2), Q(1,2), Q(3,2), Q(5,2)))

    def test_repeat_and_opposite(self):
        p = play(self.path, Q(1,2))
        self.assertEqual((p[2], p[4], p[8]), (Q(3,2), Q(5,2), Q(3,2)))
        self.assertEqual(p[4] - p[2], 1)
        self.assertEqual(play(self.path, 0), self.path)

    def test_boundary_witness(self):
        p = play(self.path, Q(1,2))
        for prior, x, y in zip((0,)+p, self.path, p):
            self.assertLessEqual(abs(x-y), Q(1,2))
            if abs(x-prior) <= Q(1,2):
                self.assertEqual(y, prior)

    def test_energy_invariant(self):
        n, j, wi, wo = 6, Q(9,125), 60, 10
        self.assertEqual(reflect(j,n), Q(1,500))
        self.assertEqual(reflect(j,-n), Q(1,500))
        self.assertEqual(Q(1,2)*reflect(j,n)*wi**2, Q(1,2)*j*wo**2)
        self.assertNotEqual(Q(1,2)*(j/n)*wi**2, Q(1,2)*j*wo**2)

    def test_losses_separate(self):
        self.assertEqual(delivered(Q(1,5),60,Q(18,25)), Q(216,25))
        self.assertEqual(12-delivered(Q(1,5),60,Q(18,25)), Q(84,25))
        self.assertEqual(reflect(Q(9,125),6)+Q(1,1000), Q(3,1000))

    def test_reject(self):
        for f, args in ((play,((1,),-1)), (reflect, (1,0)), (reflect,(-1,6)),
                        (delivered,(1,1,Q(6,5))), (delivered,(-1,1,1))):
            with self.assertRaises(ValueError):
                f(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
