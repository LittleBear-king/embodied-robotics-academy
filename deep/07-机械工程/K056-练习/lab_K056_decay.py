"""Two independent synthetic witnesses. No hardware, logs, or services."""
from math import isfinite, log, pi, sqrt
import unittest


def damping_from_peaks(peaks):
    if len(peaks) < 2 or not all(isfinite(x) and x > 0 for x in peaks):
        raise ValueError("positive finite same-polarity peaks required")
    logs = [log(a)-log(b) for a, b in zip(peaks, peaks[1:])]
    if any(x < 0 for x in logs) or max(logs)-min(logs) > 1e-9:
        raise ValueError("not constant nonnegative log decrement")
    d = sum(logs)/len(logs)
    return d, d/sqrt((2*pi)**2+d*d)


def reversal_gap(rows):
    if len(rows) < 2 or not all(isfinite(value) for row in rows for value in row):
        raise ValueError("finite series required")
    if any(f[0] <= b[0] for b, f in zip(rows, rows[1:])):
        raise ValueError("input travel must strictly increase after reversal")
    if rows[0] != (0, 0):
        raise ValueError("start in reference at reversal")
    before = rows[0]
    for row in rows[1:]:
        if row[1] != 0:
            return before[0], row[0]
        before = row
    return before[0], None


class Tests(unittest.TestCase):
    def test_same_polarity_decrement(self):
        d, z = damping_from_peaks([8, 4, 2, 1])
        self.assertAlmostEqual(d, log(2))
        self.assertAlmostEqual(z, 0.10965258099938507)

    def test_decay_does_not_prove_gap(self):
        self.assertEqual(reversal_gap([(0, 0), (1, 1), (2, 2)]), (0, 1))
        self.assertAlmostEqual(damping_from_peaks([8, 4, 2])[0], log(2))

    def test_gap_does_not_prove_decay(self):
        self.assertEqual(reversal_gap([(0, 0), (1, 0), (2, 0), (3, 1)]), (2, 3))
        self.assertEqual(damping_from_peaks([2, 2, 2]), (0, 0))

    def test_right_censored(self):
        self.assertEqual(reversal_gap([(0, 0), (1, 0), (2, 0)]), (2, None))

    def test_reject_wrong_semantics(self):
        with self.assertRaises(ValueError):
            damping_from_peaks([8, -4, 2])
        with self.assertRaises(ValueError):
            damping_from_peaks([8, 4, 3])
        with self.assertRaises(ValueError):
            reversal_gap([(0, 0), (1, 0), (1, 2)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
