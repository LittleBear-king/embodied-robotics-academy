import copy
import unittest
from stage_trace import classify, load_cases


class TraceTest(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_power_on_uses_window_sample(self):
        row = classify(self.cases['cold'])
        self.assertEqual(row['prediction'], 'media-b')
        self.assertEqual(row['observations'], ('reset-entry', 'rom-select', 'handoff', 'next-entry'))
        self.assertEqual(row['warnings'], ())

    def test_warm_uses_retained_not_live_value(self):
        row = classify(self.cases['warm'])
        self.assertEqual((row['prediction'], row['selected']), ('media-a', 'media-a'))
        self.assertNotIn('next-entry', row['observations'])

    def test_unknown_or_off_window_does_not_get_default(self):
        for case in ('unknown', 'late'):
            with self.subTest(case=case):
                row = classify(self.cases[case])
                self.assertIsNone(row['prediction'])
        self.assertEqual(classify(self.cases['late'])['selected'], 'media-b')

    def test_conflict_preserves_observations(self):
        row = classify(self.cases['conflict'])
        self.assertEqual((row['prediction'], row['selected']), ('media-b', 'media-a'))
        self.assertEqual(row['warnings'], ('predicted and observed selection differ',))

    def test_out_of_order_and_stale_trace_rejected(self):
        a = copy.deepcopy(self.cases['cold'])
        a['events'][1]['seq'] = 1
        with self.assertRaises(ValueError):
            classify(a)
        b = copy.deepcopy(self.cases['cold'])
        b['events'][0]['run'] = 'previous'
        with self.assertRaises(ValueError):
            classify(b)
