"""Normalized synthetic heat surrogate; no temperature rating or hardware."""
from fractions import Fraction as F
import unittest


def propagate(torque, retention, start=0):
    if not torque or not 0 <= retention < 1 or start < 0:
        raise ValueError("nonempty ideal cycle, retention in [0, 1), nonnegative start")
    x = F(start)
    out = []
    for t in torque:
        x = retention*x + F(t)**2
        out.append(x)
    return tuple(out)


def periodic(torque, retention):
    end = propagate(torque, retention)[-1]
    start = end/(1 - retention**len(torque))
    return start, propagate(torque, retention, start)


def mean_heat(torque):
    if not torque:
        raise ValueError("nonempty cycle required")
    return sum(F(t)**2 for t in torque)/len(torque)


class Tests(unittest.TestCase):
    retention = F(1, 2)

    def test_same_peak_different_duty(self):
        a, b = [4, 0, 0, 0], [4, 4, 0, 0]
        self.assertEqual((max(a), max(b)), (4, 4))
        self.assertEqual((mean_heat(a), mean_heat(b)), (4, 8))
        self.assertEqual((max(periodic(a, self.retention)[1]), max(periodic(b, self.retention)[1])),
                         (F(256, 15), F(128, 5)))

    def test_equal_mean_different_order(self):
        a, b = [4, 4, 0, 0], [4, 0, 4, 0]
        self.assertEqual(mean_heat(a), mean_heat(b))
        self.assertGreater(max(periodic(a, self.retention)[1]), max(periodic(b, self.retention)[1]))

    def test_periodic_closure_and_balance(self):
        a = [4, 4, 0, 0]
        start, states = periodic(a, self.retention)
        self.assertEqual(states[-1], start)
        self.assertEqual((1-self.retention)*sum(states)/len(states), mean_heat(a))

    def test_no_cooling_by_torque_sign(self):
        self.assertEqual(propagate([4, -4, 0], self.retention),
                         propagate([4, 4, 0], self.retention))

    def test_invalid(self):
        for args in [([], self.retention), ([4], F(1)), ([4], F(-1)), ([4], self.retention, -1)]:
            with self.assertRaises(ValueError):
                propagate(*args)


if __name__ == "__main__":
    unittest.main(verbosity=2)
