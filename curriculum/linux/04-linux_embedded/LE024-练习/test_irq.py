import copy
import unittest
from pathlib import Path

from irq import audit, load


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.packet = load(Path(__file__).with_name('sample.json'))

    def check(self, name, packet=None):
        return audit(packet if packet is not None else self.packet, name)

    def test_same_local_number_two_domains(self):
        a, b = self.check('panel'), self.check('light')
        self.assertEqual(a['declared'][0][1], b['declared'][0][1])
        self.assertNotEqual(a['declared'][0][0], b['declared'][0][0])

    def test_edges_and_levels_decode_differently(self):
        self.assertEqual(self.check('panel')['declared'][0][2], 'falling')
        self.assertEqual(self.check('light')['declared'][0][2], 'high-level')

    def test_mixed_width_and_extended_priority(self):
        result = self.check('bridge')
        self.assertEqual(result['declared'], [
            ['D', 7, 'falling'], ['S', 9, 'not-encoded']])
        self.assertEqual(result['notes'], ['legacy-shadowed'])

    def test_missing_parent_width_flags_and_topology(self):
        for name, error in [('orphan', 'missing-parent'),
                            ('short', 'short-specifier'),
                            ('alien', 'unknown-trigger'),
                            ('crossing', 'nexus-out-of-scope'),
                            ('wide', 'local-out-of-range')]:
            with self.subTest(name=name):
                self.assertEqual(self.check(name)['errors'], [error])
                self.assertEqual(self.check(name)['declared'], [])

    def test_explicit_empty_parent_does_not_fall_back(self):
        p = copy.deepcopy(self.packet)
        p['consumers']['panel']['parent'] = ''
        self.assertEqual(self.check('panel', p)['errors'], ['missing-parent'])

    def test_binding_evidence_is_independent(self):
        self.assertEqual(self.check('panel')['missing'], ['delivery'])
        self.assertEqual(self.check('light')['missing'],
                         ['provider-map', 'handler', 'delivery'])
        self.assertEqual(self.check('panel')['observed'], {'linux_irq': 41})
        self.assertEqual(self.check('light')['observed'], {})

    def test_equal_number_does_not_join_wrong_domain_or_round(self):
        for key, value in [('domain', 'M'), ('round', 'boot-2')]:
            p = copy.deepcopy(self.packet)
            p['observations'][0][key] = value
            self.assertEqual(self.check('panel', p)['missing'],
                             ['provider-map', 'handler', 'delivery'])
