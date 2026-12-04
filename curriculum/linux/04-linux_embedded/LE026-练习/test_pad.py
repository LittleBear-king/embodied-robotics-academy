import unittest
from pads import audit, load


class PadTests(unittest.TestCase):
    def setUp(self):
        self.doc = load()

    def test_same_logical_opposite_electrical(self):
        self.assertEqual(audit(self.doc, 'gate')['drive'], 'drive-low')
        self.assertEqual(audit(self.doc, 'lamp')['drive'], 'drive-high')

    def test_release_is_not_drive_high(self):
        a = audit(self.doc, 'notice')
        self.assertEqual((a['drive'], a['level'], a['check']),
                         ('release', 'high', 'no-fixed-prediction'))
        self.doc['declarations']['notice']['logical'] = 1
        self.assertEqual(audit(self.doc, 'notice')['drive'], 'drive-low')

    def test_input_decodes_without_driving(self):
        a = audit(self.doc, 'sense')
        self.assertEqual((a['drive'], a['input_logic']), ('input', 1))

    def test_input_rejects_output_request(self):
        self.doc['declarations']['sense']['logical'] = 0
        self.assertEqual(audit(self.doc, 'sense')['check'], 'invalid-input-request')

    def test_non_gpio_blocks_logic_even_with_sample(self):
        a = audit(self.doc, 'stream')
        self.assertEqual((a['drive'], a['level'], a['check']),
                         (None, 'high', 'not-gpio'))

    def test_wrong_round_phase_and_point(self):
        self.assertEqual(audit(self.doc, 'unseen')['observation'], 'missing')
        self.assertIsNone(audit(self.doc, 'unseen')['input_logic'])

    def test_conflict_not_silent_repair(self):
        a = audit(self.doc, 'mismatch')
        self.assertEqual((a['drive'], a['level'], a['check']),
                         ('drive-low', 'high', 'mismatch'))

    def test_duplicate_is_ambiguous(self):
        self.doc['observations'].append(self.doc['observations'][0][:])
        a = audit(self.doc, 'gate')
        self.assertEqual((a['observation'], a['level']), ('ambiguous', None))
