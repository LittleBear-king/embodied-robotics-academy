import unittest
from ownership import inspect, load_bundle


NODE = '/soc/i2c@200/sensor@2a'
OTHER = '/soc/i2c@300/sensor@2a'


class OwnershipTest(unittest.TestCase):
    def setUp(self):
        self.tree, self.placement, self.bindings = load_bundle()

    def audit(self):
        return inspect(self.tree, self.placement, self.bindings)

    def test_external_child_under_on_chip_controller(self):
        rows = self.audit()
        row = rows[NODE]
        self.assertEqual(row['parent'], '/soc/i2c@200')
        self.assertEqual(row['parent_kind'], 'i2c-bus')
        self.assertEqual(row['ownership'], 'board')
        self.assertEqual(rows[row['parent']]['ownership'], 'chip')

    def test_order_and_full_path_are_preserved(self):
        rows = self.audit()
        self.assertEqual(rows[NODE]['compatible'], ('lesson,thermal-b2', 'lesson,thermal-class'))
        self.assertEqual(rows[NODE]['compatible'], rows[OTHER]['compatible'])
        self.assertNotEqual(rows[NODE]['parent'], rows[OTHER]['parent'])

    def test_binding_is_separate_from_declaration(self):
        rows = self.audit()
        self.assertEqual(rows[NODE]['binding'], 'thermal-demo-driver')
        self.assertIsNone(rows[OTHER]['binding'])
        self.assertEqual(rows[OTHER]['status'], 'disabled')
        self.bindings['observations'] = []
        self.assertIsNone(self.audit()[NODE]['binding'])

    def test_owner_is_not_inferred_from_path(self):
        del self.placement['nodes'][NODE]
        self.assertEqual(self.audit()[NODE]['ownership'], 'unknown')

    def test_stale_or_unmatched_binding_is_rejected(self):
        self.bindings['tree'] = 'wrong-tree'
        with self.assertRaises(ValueError):
            self.audit()
        self.bindings['tree'] = self.tree['tree']
        self.bindings['observations'][0]['path'] = '/sensor@2a'
        with self.assertRaises(ValueError):
            self.audit()

    def test_duplicate_siblings_are_rejected(self):
        self.tree['root']['children'].append(self.tree['root']['children'][0])
        with self.assertRaises(ValueError):
            self.audit()
