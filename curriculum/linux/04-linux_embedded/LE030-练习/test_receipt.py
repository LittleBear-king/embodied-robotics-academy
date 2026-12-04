import unittest
from receipt import audit, load


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def test_static_outcomes_and_locators(self):
        report = audit(self.data)
        self.assertEqual([r[1] for r in report['static']],
                         ['aligned', 'conflict', 'aligned', 'missing-reference'])
        self.assertEqual(report['static'][1][2:],
                         [['D:irq', 'paper-int/7/falling'], ['S:3C', 'paper-int/7/rising']])

    def test_binding_does_not_prove_delivery(self):
        report = audit(self.data)
        self.assertEqual([r[1] for r in report['observed']],
                         ['observed', 'observed', 'missing'])
        self.assertEqual(report['excluded'], ['L:03', 'L:04', 'L:05'])

    def test_wrong_source_rev_or_part_blocks_join(self):
        for field, value in [('revision', 'A'), ('part', 'U9')]:
            with self.subTest(field=field):
                data = load()
                data['schematic'][field] = value
                self.assertEqual(audit(data)['decision'], 'identity-mismatch')
                self.assertNotIn('static', audit(data))

    def test_duplicate_observation_is_ambiguous(self):
        self.data['log']['rows'].append(self.data['log']['rows'][0][:])
        self.assertEqual(audit(self.data)['observed'][0][1], 'ambiguous')

    def test_explicit_negative_is_not_missing(self):
        self.data['log']['rows'][1][-1] = 'not-attached'
        self.assertEqual(audit(self.data)['observed'][1][1], 'different-outcome')

    def test_fully_supported_packet_not_hardware_release(self):
        notes = self.data['schematic']['notes']
        notes['interrupt'][1] = 'paper-int/7/falling'
        notes['reset'] = ['S:4A', 'assert-low']
        self.data['log']['rows'][2][3] = 'round-1'
        self.assertEqual(audit(self.data)['decision'], 'document-receipt-only')

    def test_default_is_held(self):
        self.assertEqual(audit(self.data)['decision'], 'hold')
