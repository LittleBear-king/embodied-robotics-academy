from fractions import Fraction as F
import unittest


def compare(voltage, current, *, bounds):
    """Rows: (run, clock, reference, from_ms, to_ms, held_value)."""
    if not voltage or len(voltage) != len(current):
        raise ValueError("missing partner")
    start, end = map(F, bounds)
    if end <= start:
        raise ValueError("invalid window")
    identity = voltage[0][:3]
    if len(identity) != 3 or not all(identity):
        raise ValueError("unknown reference")
    v_sum = i_sum = positive = negative = F(0)
    cursor = start
    for v, i in zip(voltage, current):
        if len(v) != 6 or len(i) != 6 or v[:3] != identity or i[:3] != identity:
            raise ValueError("unmatched reference")
        left, right, volts = map(F, v[3:])
        a, b, amps = map(F, i[3:])
        if a != left or b != right:
            raise ValueError("misaligned pair")
        if left != cursor or not left < right <= end:
            raise ValueError("gap, overlap, order or overrun")
        cursor = right
        dt = right - left
        v_sum += dt * volts
        i_sum += dt * amps
        energy = dt * volts * amps
        positive += max(energy, F(0))
        negative += max(-energy, F(0))
    if cursor != end:
        raise ValueError("incomplete window")
    duration = end - start
    v_mean, i_mean = v_sum / duration, i_sum / duration
    p_mean = (positive - negative) / duration
    product = v_mean * i_mean
    return v_mean, i_mean, p_mean, product, p_mean - product, positive, negative


def rows(values, edges=(0, 1, 2), *, run="boot-A", clock="ms-A", reference="boundary-A"):
    return [(run, clock, reference, a, b, x) for a, b, x in zip(edges, edges[1:], values)]


class Tests(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(compare(rows((2, 6)), rows((1, 3)), bounds=(0, 2)),
                         (4, 2, 10, 8, 2, 20, 0))
        self.assertEqual(compare(rows((2, 6)), rows((3, 1)), bounds=(0, 2)),
                         (4, 2, 6, 8, -2, 12, 0))
        self.assertEqual(compare(rows((2, 6)), rows((2, 2)), bounds=(0, 2)),
                         (4, 2, 8, 8, 0, 16, 0))

    def test_unequal_signed(self):
        edges = (0, 1, 4)
        v, i = rows((2, 6), edges), rows((3, -1), edges)
        self.assertEqual(compare(v, i, bounds=(0, 4)),
                         (5, 0, -3, 0, -3, 6, 18))
        iv = rows((-2, -6), edges)
        self.assertEqual(compare(iv, i, bounds=(0, 4)),
                         (-5, 0, 3, 0, 3, 18, 6))
        thirds = (0, "1/3", 1)
        self.assertEqual(compare(rows((0, 3), thirds), rows((3, 0), thirds), bounds=(0, 1)),
                         (2, 1, 0, 2, -2, 0, 0))

    def test_defective_windows(self):
        v = rows((2, 6))
        bad = [rows((1, 3), (1, 2, 3)), rows((1, 3), (0, "1/2", 2)),
               rows((1, 3), run="boot-B"), rows((1, 3), clock="ms-B"),
               rows((1, 3), reference="boundary-B"), v[::-1], v[:1],
               v[:1] + v[:1], v[:1] + [(*v[1][:3], 1, 1, 6)]]
        for i in bad:
            with self.subTest(i=i), self.assertRaises(ValueError):
                compare(v, i, bounds=(0, 2))
        for edges in ((0, 1, 1), (0, 1, 3)):
            bad_v = rows((2, 6), edges)
            with self.assertRaises(ValueError):
                compare(bad_v, bad_v, bounds=(0, 2))
        gap = v[:1] + [(*v[1][:3], "3/2", 2, 6)]
        with self.assertRaises(ValueError):
            compare(gap, gap, bounds=(0, 2))
        with self.assertRaises(ValueError):
            compare(v, v, bounds=(0, 3))


if __name__ == "__main__":
    unittest.main(verbosity=2)
