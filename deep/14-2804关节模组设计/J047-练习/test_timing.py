import cmath
import math
from unittest import TestCase
from timing import FS, TAPS, measured_ratio, report, sample_output, synthetic, validate_times


class TimingTest(TestCase):
    def test_phase_and_delay_analytic(self):
        gain, phase = report(10)
        omega = math.pi / 4
        magnitude = math.sin(2 * omega) / (4 * math.sin(omega / 2))
        self.assertAlmostEqual(gain, magnitude)
        self.assertAlmostEqual(phase, -112.5)
        self.assertAlmostEqual(report(5, delay_samples=0)[1], -33.75)
        self.assertAlmostEqual(report(5, delay_samples=1)[1], -56.25)

    def test_direct_fir_formula_recomposes_projection(self):
        for f in (5, 10, 15, 25, 30, 35):
            t, x = synthetic(f)
            actual = measured_ratio(t, x, sample_output(x, 1), f)
            expected = sum(w * cmath.exp(-2j * math.pi * f * (k + 1) / FS)
                           for k, w in enumerate(TAPS))
            self.assertAlmostEqual(abs(actual - expected), 0)

    def test_null_no_meaningful_phase(self):
        gain, phase = report(20)
        self.assertLess(gain, 1e-12)
        self.assertIsNone(phase)

    def test_alias_indistinguishable_on_grid(self):
        _, low = synthetic(10)
        _, high = synthetic(70)
        self.assertLess(max(abs(a-b) for a, b in zip(low, high)), 1e-12)

    def test_timing_corruption_rejected(self):
        for times in ((0, 0.0125, 0.0375), (0, 0.0125, 0.0125),
                      (0, 0.0125, 0.001), (0, 0.0125, 0.0251)):
            with self.assertRaises(ValueError):
                validate_times(times, FS)

    def test_noncoherent_missing_reference_and_shape_rejected(self):
        t, x = synthetic(10)
        for reference, observed, f in [(x, x, 5.1), ([0] * len(x), x, 10),
                                       (x, x[:-1], 10), (x, x, 40)]:
            with self.assertRaises(ValueError):
                measured_ratio(t, reference, observed, f)
