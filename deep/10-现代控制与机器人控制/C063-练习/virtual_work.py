"""Independent Cartesian finite difference and moment-arm checks for a synthetic 2R arm."""
import sys
import unittest
from math import cos, sin, pi, isfinite


def position(q, lengths):
    a, b = q
    l1, l2 = lengths
    return l1 * cos(a) + l2 * cos(a + b), l1 * sin(a) + l2 * sin(a + b)


def jacobian(q, lengths):
    a, b = q
    l1, l2 = lengths
    x2, y2 = l2 * cos(a + b), l2 * sin(a + b)
    return ((-l1 * sin(a) - y2, -y2), (l1 * cos(a) + x2, x2))


def fd(q, lengths, direction, h=1e-5):
    if not isfinite(h) or h <= 0:
        raise ValueError("finite positive step required")
    plus = position(tuple(a + h * b for a, b in zip(q, direction)), lengths)
    minus = position(tuple(a - h * b for a, b in zip(q, direction)), lengths)
    return tuple((p - m) / (2 * h) for p, m in zip(plus, minus))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def transpose_force(j, f):
    return tuple(dot(col, f) for col in zip(*j))


def moments(q, lengths, f):
    end = position(q, lengths)
    l1, _ = lengths
    elbow = l1 * cos(q[0]), l1 * sin(q[0])
    forearm = tuple(p - e for p, e in zip(end, elbow))
    return tuple(x * f[1] - y * f[0] for x, y in (end, forearm))


class Evidence(unittest.TestCase):
    def test_fd_each_column_and_direction(self):
        for q in ((0.4, -0.8), (0.7, 0.9), (-0.4, 0.0)):
            j = jacobian(q, (0.30, 0.20))
            for direction in ((1, 0), (0, 1), (.7, -.4)):
                actual = fd(q, (.30, .20), direction)
                for x, row in zip(actual, j):
                    self.assertAlmostEqual(x, dot(row, direction), places=9)

    def test_exact_hand_case_and_independent_arm_moments(self):
        q, lengths, f = (0., pi / 2), (.30, .20), (6., -2.)
        predicted = transpose_force(jacobian(q, lengths), f)
        for pair in (predicted, moments(q, lengths, f)):
            self.assertAlmostEqual(pair[0], -1.8)
            self.assertAlmostEqual(pair[1], -1.2)
        for a,b in zip(transpose_force(jacobian((.5,-.8), lengths), f),
                       moments((.5,-.8), lengths, f)):
            self.assertAlmostEqual(a,b)

    def test_power_with_direct_fd_and_wrong_transpose_witness(self):
        q, lengths, f, rate = (0., pi / 2), (.30, .20), (6., -2.), (.4, -.7)
        j = jacobian(q, lengths)
        observed = dot(fd(q, lengths, rate), f)
        self.assertAlmostEqual(observed, .12, places=9)
        self.assertAlmostEqual(dot(transpose_force(j, f), rate), observed, places=9)
        self.assertGreater(abs(dot(tuple(dot(row, f) for row in j), rate) - observed), 1)

    def test_rank_loss_left_and_right_null(self):
        q, lengths = (0., 0.), (.30, .20)
        j = jacobian(q, lengths)
        self.assertEqual(transpose_force(j, (10., 0.)), (0., 0.))
        for row in j:
            self.assertAlmostEqual(dot(row, (.2, -.5)), 0)
        self.assertLess(max(map(abs, fd(q, lengths, (.2, -.5)))), 1e-10)

    def test_static_external_force_sign(self):
        q, lengths = (.4, -.8), (.30, .20)
        tau_ext = transpose_force(jacobian(q, lengths), (1.6, -3.2))
        balancing = tuple(-x for x in tau_ext)
        self.assertGreater(max(map(abs, tau_ext)), .3)
        self.assertEqual(tuple(a + b for a, b in zip(tau_ext, balancing)), (0., 0.))
        with self.assertRaises(ValueError):
            fd(q, lengths, (.2, -.5), 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        q, lengths, f, rate = (0., pi / 2), (.30, .20), (6., -2.), (.4, -.7)
        j = jacobian(q, lengths)
        print("joint", transpose_force(j, f), "moments", moments(q, lengths, f))
        print("cartesian fd", dot(fd(q, lengths, rate), f),
              "joint", dot(transpose_force(j, f), rate),
              "wrong", dot(tuple(dot(row, f) for row in j), rate))
    else:
        unittest.main()
