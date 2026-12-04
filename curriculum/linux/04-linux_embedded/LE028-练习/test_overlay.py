import unittest
from copy import deepcopy
from overlay import apply, diff, load


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.doc = load()
        self.base = self.doc['baseline']

    def test_change_add_and_unrelated_preservation(self):
        result = apply(self.base, self.doc['first'])
        self.assertEqual(diff(self.base, result), [
            ['changed', '/scene', 'paper,mode', 'plain', 'marked'],
            ['added-node', '/scene/note', {'paper,text': 'review'}],
        ])
        self.assertEqual(result['/margin'], self.base['/margin'])
        self.assertEqual(result['/scene']['paper,keep'], 'fixed')

    def test_baseline_is_preserved(self):
        backup = deepcopy(self.base)
        apply(self.base, self.doc['first'])['/scene']['paper,keep'] = 'changed'
        self.assertEqual(self.base, backup)

    def test_missing_target_and_failed_stage(self):
        candidate = apply(self.base, self.doc['first'])
        for tree in (self.base, candidate):
            backup = deepcopy(tree)
            with self.assertRaisesRegex(ValueError, 'missing-target'):
                apply(tree, self.doc['bad'])
            self.assertEqual(tree, backup)

    def test_order_matters_for_second_target(self):
        with self.assertRaisesRegex(ValueError, 'missing-target'):
            apply(self.base, self.doc['second'])
        result = apply(apply(self.base, self.doc['first']), self.doc['second'])
        self.assertEqual(result['/scene/note']['paper,text'], 'revised')

    def test_inverse_view_is_not_inverse_patch(self):
        candidate = apply(self.base, self.doc['first'])
        self.assertEqual(diff(candidate, self.base), [
            ['changed', '/scene', 'paper,mode', 'marked', 'plain'],
            ['removed-node', '/scene/note', {'paper,text': 'review'}],
        ])
        self.assertEqual(diff(self.base, deepcopy(self.base)), [])

    def test_existing_child_outside_model(self):
        candidate = apply(self.base, self.doc['first'])
        with self.assertRaisesRegex(ValueError, 'child-already-present'):
            apply(candidate, self.doc['first'])

    def test_property_add_remove_are_distinct_from_node_changes(self):
        candidate = apply(self.base, {'target': '/scene', 'set': {'paper,new': 'tag'},
                                      'children': {}})
        self.assertEqual(diff(self.base, candidate),
                         [['added-property', '/scene', 'paper,new', 'tag']])
        self.assertEqual(diff(candidate, self.base),
                         [['removed-property', '/scene', 'paper,new', 'tag']])
