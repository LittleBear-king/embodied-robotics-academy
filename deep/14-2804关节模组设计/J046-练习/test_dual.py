from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from dual import DEMO, check, fit


class DualTest(TestCase):
    def test_manually_recomputed_rows_and_parameters(self):
        self.assertEqual(tuple(r.residual for r in DEMO),
                         (F(1, 100), F(5, 100), F(8, 100), F(7, 100), F(3, 100)))
        self.assertEqual(fit(*DEMO[:4]), dict(offset_rad=F(3, 100), play_rad=F(4, 100),
                             compliance_rad_per_Nm=F(1, 100), drift_rad_per_s=F(1, 500)))

    def test_heldout_recomposes_independent_mixed_sign_record(self):
        fitted = fit(*DEMO[:4])
        self.assertEqual(check(fitted, DEMO[-1]), 0)
        altered = replace(DEMO[-1], output_unwrapped_rad=F(8, 100))
        self.assertEqual(check(fitted, altered), F(-1, 100))

    def test_raw_wrap_and_motor_to_output_are_distinct(self):
        # Rational angular increment stands for a synthetic wrap correction error;
        # moving both heads together at ratio 4 cancels at residual level.
        row = DEMO[0]
        both = replace(row, motor_unwrapped_rad=row.motor_unwrapped_rad + 4,
                       output_unwrapped_rad=row.output_unwrapped_rad + 1)
        self.assertEqual(both.residual, row.residual)
        self.assertEqual(replace(row, motor_unwrapped_rad=row.motor_unwrapped_rad + 4).residual,
                         row.residual + 1)

    def test_time_load_direction_confounders_rejected(self):
        a, b, c, d = DEMO[:4]
        for args in ((a, b, replace(c, time_s=1), d), (a, b, c, replace(d, torque_Nm=F(1))),
                     (a, replace(b, direction=-1), c, d), (a, b, c, replace(d, time_s=0))):
            with self.assertRaisesRegex(ValueError, 'confounded'):
                fit(*args)

    def test_unmatched_times_and_unknown_branch_refused(self):
        for row in (replace(DEMO[1], same_event=False), replace(DEMO[1], direction=0)):
            with self.assertRaisesRegex(ValueError, 'matched'):
                fit(DEMO[0], row, DEMO[2], DEMO[3])

    def test_inconsistent_under_declared_sign_convention(self):
        a, b, c, d = DEMO[:4]
        with self.assertRaisesRegex(ValueError, 'sign'):
            fit(a, b, replace(c, output_unwrapped_rad=F(1, 2)), d)
