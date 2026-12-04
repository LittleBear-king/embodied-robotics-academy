from dataclasses import dataclass
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Window:
    context: tuple                 # sensor, range, reference, unit, clock
    epoch: str                     # shared offset group
    time: F
    offset: F                     # representative signed residual
    local_bound: F                # absolute window error, not standard deviation


def propagate(a, b, t, raw, *, shared_bound, departure_bound, raw_bound):
    if (len(a.context) != 5 or not all(a.context) or a.context != b.context
            or not a.epoch or a.epoch != b.epoch):
        raise ValueError("incomparable windows")
    if not a.time < b.time or not a.time <= t <= b.time:
        raise ValueError("invalid time or extrapolation")
    if min(a.local_bound, b.local_bound, shared_bound, departure_bound, raw_bound) < 0:
        raise ValueError("negative radius")
    w = F(t-a.time) / F(b.time-a.time)
    correction = (1-w)*a.offset + w*b.offset
    bias_radius = shared_bound + (1-w)*a.local_bound + w*b.local_bound + departure_bound
    corrected = raw - correction
    r = bias_radius + raw_bound
    return corrected-r, corrected+r


def mean_variance(shared_variance, independent_variance, weights):
    weights = tuple(map(F, weights))
    if (min(shared_variance, independent_variance) < 0 or not weights
            or min(weights) < 0 or sum(weights) != 1):
        raise ValueError("invalid variance or weights")
    return shared_variance + independent_variance * sum(w*w for w in weights)


def at_most(lo, hi, limit):
    if lo > hi:
        raise ValueError("reversed interval")
    return "pass" if hi <= limit else "fail" if lo > limit else "unknown"


K = ("sensor-A", "range-A", "zero-A", "mA", "clock-A")
A = Window(K, "epoch-A", 0, 2, 1)
B = Window(K, "epoch-A", 10, 6, 3)


class Tests(unittest.TestCase):
    def test_interval(self):
        for t, expected in ((0, (12, 24)), (5, (9, 23)), (10, (6, 22))):
            self.assertEqual(propagate(A, B, t, 20, shared_bound=2,
                                       departure_bound=1, raw_bound=2), expected)
        lo, hi = propagate(A, B, 5, 20, shared_bound=2, departure_bound=1, raw_bound=2)
        self.assertEqual([at_most(lo, hi, x) for x in (8, 9, 22, 23)],
                         ["fail", "unknown", "unknown", "pass"])

    def test_variance(self):
        self.assertEqual(mean_variance(4, 9, [F(1,100)]*100), F(409,100))
        self.assertEqual(mean_variance(4, 9, [F(1,4), F(3,4)]), F(77,8))
        self.assertEqual(mean_variance(4, 0, [F(1,100)]*100), 4)

    def test_reject(self):
        for a,b,t,s in [(A, B, 11, 2), (A, A, 0, 2), (A, B, 1, -1),
                        (A, Window(K, "epoch-B", 10, 6, 3), 5, 2),
                        (A, Window((*K[:3], "A", K[4]), "epoch-A", 10, 6, 3), 5, 2)]:
            with self.assertRaises(ValueError):
                propagate(a,b,t,20,shared_bound=s,departure_bound=1,raw_bound=2)
        with self.assertRaises(ValueError):
            mean_variance(4, 9, [F(1,4), F(1,4)])
        with self.assertRaises(ValueError):
            at_most(10, 9, 9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
