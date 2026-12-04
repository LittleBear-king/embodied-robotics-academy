import copy
import unittest
from replay import replay, load_bundle


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.plan, self.traces = load_bundle()

    def row(self, name):
        return replay(self.plan, self.traces[name])

    def test_each_slot_reaches_a_complete_classroom_ledger(self):
        for name, slot in [('alpha_ok', 'alpha'), ('beta_ok', 'beta')]:
            with self.subTest(name=name):
                row = self.row(name)
                self.assertEqual(row['slot'], slot)
                self.assertEqual(row['rows'], dict.fromkeys(('selection', 'handoff', 'root', 'service'), 'match'))
                self.assertEqual(row['result'], 'complete-in-fixture')

    def test_root_mismatch_is_not_erased_by_service(self):
        row = self.row('wrong_root')
        self.assertEqual(row['rows']['root'], 'mismatch')
        self.assertEqual(row['rows']['service'], 'match')
        self.assertEqual(row['first_gap'], 'root')
        self.assertEqual(row['result'], 'hold')

    def test_gap_is_not_a_failure_or_an_inferred_handoff(self):
        row = self.row('missing_handoff')
        self.assertEqual(row['rows']['handoff'], 'not-observed')
        self.assertEqual(row['rows']['root'], 'match')
        self.assertEqual(row['first_gap'], 'handoff')

    def test_service_version_and_missing_selection(self):
        self.assertEqual(self.row('wrong_service')['first_gap'], 'service')
        row = self.row('no_selection')
        self.assertIsNone(row['slot'])
        self.assertEqual(row['rows']['root'], 'unresolved')
        self.assertEqual(row['first_gap'], 'selection')

    def test_cross_run_wrong_source_and_reverse_order_are_rejected(self):
        for field, value in [('run', 'previous'), ('source', 'guessed'),
                             ('seq', 1)]:
            item = copy.deepcopy(self.traces['alpha_ok'])
            item['events'][1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay(self.plan, item)
