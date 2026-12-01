from dataclasses import replace
from unittest import TestCase
from protect import demo, offline_replay


class ProtectionTest(TestCase):
    def test_short_pulse_can_be_invisible_to_periodic_observer(self):
        trace = demo()
        result = offline_replay(trace)
        self.assertEqual(result['observed'], [(0, 2), (10, 2)])
        self.assertEqual(result['first_comparison'], 3)
        self.assertEqual(result['sticky_paper_flags'], [False] * 3 + [True] * 9)
        self.assertEqual(next(t.instant for t in reversed(trace) if abs(t.reference_current) > 8), 5)

    def test_request_limit_never_substitutes_for_measurement(self):
        result = offline_replay(demo())
        self.assertEqual(result['bounded_paper_requests'], [(0, 5), (10, -5)])
        self.assertEqual(result['first_comparison'], 3)

    def test_missing_evidence_is_not_no_trip(self):
        a = offline_replay(demo(), independent_evidence=False)
        b = offline_replay(tuple(replace(d, reference_current=0) for d in demo()))
        self.assertEqual(a['first_comparison'], b['first_comparison'])
        self.assertEqual(a['independent_path'], 'unverified')
        self.assertIsNone(a['sticky_paper_flags'])
        self.assertFalse(any(b['sticky_paper_flags']))

    def test_threshold_equality_and_sign(self):
        exactly = tuple(replace(row, reference_current=-8) for row in demo())
        self.assertIsNone(offline_replay(exactly)['first_comparison'])
        later = exactly[:7] + (replace(exactly[7], reference_current=-9),) + exactly[8:]
        self.assertEqual(offline_replay(later)['first_comparison'], 7)

    def test_observer_change_does_not_move_independent_comparison(self):
        self.assertGreater(len(offline_replay(demo(), sample_step=1)['observed']), 2)
        self.assertEqual(offline_replay(demo(), sample_step=1)['first_comparison'], 3)

    def test_incomplete_trace_refused(self):
        with self.assertRaises(ValueError):
            offline_replay(demo()[1:])
