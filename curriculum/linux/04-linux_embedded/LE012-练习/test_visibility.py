import copy
import unittest
from visibility import summarize, load_cases


class VisibilityTest(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_full_run_separates_readiness_from_probe_result(self):
        rows = summarize(self.cases['full'])
        self.assertEqual(rows['rom']['observed'], ('rom-exec',))
        self.assertEqual(rows['training']['verdict'], 'not-qualified-before-init')
        self.assertEqual(rows['ready']['observed'], ())
        self.assertEqual(rows['later']['verdict'], 'ddr-result-after-ready')
        self.assertEqual(rows['later']['observed'], ('ddr-read-ok',))

    def test_missing_readiness_is_not_inferred_from_success_text(self):
        rows = summarize(self.cases['gap'])
        self.assertEqual(rows['ready']['marker'], 'not-observed')
        self.assertEqual(rows['later']['observed'], ('ddr-read-ok',))
        self.assertEqual(rows['later']['verdict'], 'readiness-unconfirmed')

    def test_ready_is_not_a_read_result(self):
        rows = summarize(self.cases['ready_only'])
        self.assertEqual(rows['ready']['marker'], 'observed')
        self.assertEqual(rows['later']['verdict'], 'no-ddr-result')

    def test_cross_run_merge_is_rejected(self):
        sample = copy.deepcopy(self.cases['gap'])
        sample['events'][0]['run'] = 'some-other-run'
        with self.assertRaises(ValueError):
            summarize(sample)

    def test_wrong_source_and_reversed_sequence_are_rejected(self):
        for key, value in [('source', 'not-the-designated-source'), ('seq', 3)]:
            value_changed = copy.deepcopy(self.cases['full'])
            value_changed['events'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize(value_changed)
