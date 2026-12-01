from fractions import Fraction as F
from unittest import TestCase
from measure import Record, calibrate, estimate


class MeasurementTest(TestCase):
    def test_two_reference_independent_forward_prediction(self):
        bias, gain = calibrate(Record(1848), Record(2248), F(2))
        self.assertEqual((bias, gain), (F(2048), F(100)))
        self.assertEqual(bias + F(5, 4)*gain, 2173)
        self.assertEqual(estimate(Record(2173), bias, gain)[0], F(5, 4))

    def test_independent_corner_and_negative_ordering(self):
        kw = dict(bias_half=F(2), gain_half=F(2))
        positive = estimate(Record(2173), F(2048), F(100), **kw)
        negative = estimate(Record(1923), F(2048), F(100), **kw)
        self.assertEqual(positive, (F(5, 4), (F(245, 204), F(255, 196))))
        self.assertEqual(negative, (-positive[0], (-positive[1][1], -positive[1][0])))

    def test_near_zero_interval_crosses(self):
        _, interval = estimate(Record(2048), F(2048), F(100), bias_half=F(2), gain_half=F(2))
        self.assertLess(interval[0], 0)
        self.assertGreater(interval[1], 0)

    def test_plausible_bad_window_wont_be_corrected(self):
        for row in (Record(2173, False), Record(2173, True, "old"), Record(0), Record(4095)):
            with self.assertRaises(ValueError):
                estimate(row, F(2048), F(100))

    def test_invalid_gain_or_reversed_calibration_refused(self):
        with self.assertRaises(ValueError):
            estimate(Record(2173), F(2048), F(100), gain_half=F(100))
        with self.assertRaises(ValueError):
            calibrate(Record(2248), Record(1848), F(2))

    def test_same_code_bias_shift_changes_small_signal_estimate(self):
        self.assertEqual(estimate(Record(2048), F(2049), F(100))[0], F(-1, 100))
        self.assertEqual(estimate(Record(2048), F(2047), F(100))[0], F(1, 100))
