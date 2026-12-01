"""Exact fractions on synthetic supports. No live device or model input."""
from fractions import Fraction as F
import unittest


def contact(m, down, up, duration, g, profile):
    if m <= 0 or down < 0 or up < 0 or duration <= 0 or g < 0:
        raise ValueError("invalid synthetic input")
    if profile not in ("box", "triangle"):
        raise ValueError("undefined pulse")
    net_impulse = F(m) * (down + up)
    net_avg = net_impulse / duration
    weight = F(m) * g
    factor = 2 if profile == "triangle" else 1
    return net_impulse, net_impulse + weight * duration, weight + net_avg, weight + factor * net_avg


class Tests(unittest.TestCase):
    def test_same_impulse_different_times(self):
        self.assertEqual(contact(2, 1, 0, F(1, 10), 10, "box"), (2, 4, 40, 40))
        self.assertEqual(contact(2, 1, 0, F(1, 5), 10, "box"), (2, 6, 30, 30))

    def test_pulse_changes_peak_not_area(self):
        self.assertEqual(contact(2, 1, 0, F(1, 10), 10, "triangle"), (2, 4, 40, 60))
        self.assertEqual(contact(2, 1, 0, F(1, 5), 10, "triangle"), (2, 6, 30, 40))

    def test_external_impulse_reconstructs_velocity(self):
        net, total, _, _ = contact(3, 2, 1, F(1, 4), 10, "triangle")
        self.assertEqual(net, 9)
        self.assertEqual(total - 3 * 10 * F(1, 4), 3 * (1 - (-2)))

    def test_zero_momentum_change_not_zero_contact(self):
        self.assertEqual(contact(2, 0, 0, 1, 10, "triangle"), (0, 20, 20, 20))

    def test_invalid(self):
        for args in [(0, 1, 0, 1, 10, "box"), (2, 1, 0, 0, 10, "box"),
                     (2, -1, 0, 1, 10, "box"), (2, 1, 0, 1, 10, "guess")]:
            with self.assertRaises(ValueError):
                contact(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
