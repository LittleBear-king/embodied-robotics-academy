import unittest
from objects import audit, load, plan


class ObjectTests(unittest.TestCase):
    def setUp(self):
        self.docs = load()

    def test_module_composition_and_bound_inventory(self):
        report = audit(self.docs)
        self.assertEqual(report['status'], 'inventory-consistent-only')
        self.assertEqual(report['plan'], {'kind': 'module', 'target': 'meter/desk_meter.ko',
                                         'members': ['core.o', 'codec.o', 'note.o']})

    def test_parent_gate_masks_local_yes(self):
        self.assertEqual(plan({'DESK_ROUTE': 'n', 'DESK_METER': 'y', 'DESK_NOTE': 'y'}),
                         {'kind': 'not-visited', 'target': None, 'members': []})

    def test_child_disabled(self):
        self.assertEqual(plan({'DESK_ROUTE': 'y', 'DESK_METER': 'n', 'DESK_NOTE': 'y'})['kind'],
                         'omitted')

    def test_builtin_not_module(self):
        p = plan({'DESK_ROUTE': 'y', 'DESK_METER': 'y', 'DESK_NOTE': 'n'})
        self.assertEqual(p, {'kind': 'builtin', 'target': 'meter/desk_meter.o',
                             'members': ['core.o', 'codec.o']})

    def test_optional_member_is_not_a_standalone_target(self):
        self.assertEqual(plan({'DESK_ROUTE': 'y', 'DESK_METER': 'm', 'DESK_NOTE': 'n'})['members'],
                         ['core.o', 'codec.o'])

    def test_unknown_values_explicitly_outside_contract(self):
        for symbol, value in [('DESK_ROUTE', 'm'), ('DESK_NOTE', 'm'), ('DESK_METER', '?')]:
            c = {'DESK_ROUTE': 'y', 'DESK_METER': 'm', 'DESK_NOTE': 'y'}
            c[symbol] = value
            with self.subTest(symbol=symbol), self.assertRaisesRegex(ValueError, 'unsupported'):
                plan(c)

    def test_same_release_cannot_repair_other_batch(self):
        self.docs['packet']['inventory']['identity'][-1] = 'batch-6'
        self.assertEqual(audit(self.docs)['status'], 'identity-mismatch')

    def test_rule_bytes_and_inventory_are_separate_questions(self):
        self.docs['child.paper'] += b'\n'
        self.assertEqual(audit(self.docs)['status'], 'rule-fingerprint-mismatch')
        self.docs = load()
        self.docs['packet']['inventory']['members'].reverse()
        self.assertEqual(audit(self.docs)['status'], 'inventory-mismatch')
