import copy
import unittest
from expansion import compose, load_recipe


class SourceMapTest(unittest.TestCase):
    def setUp(self):
        self.files, self.entries = load_recipe()

    def test_include_and_property_winner_have_different_source_positions(self):
        result = compose(self.files, 'main.dts')
        row = result['nodes']['/soc/port@20']
        self.assertEqual(row['origin'], ('soc.dtsi', 2, ('main.dts', 'board.dtsi', 'soc.dtsi')))
        self.assertEqual(row['props']['status'], 'disabled')
        self.assertEqual(tuple(item['origin'][0] for item in row['history']['status']),
                         ('soc.dtsi', 'board.dtsi', 'late.dtsi'))

    def test_forward_link_maps_to_final_path(self):
        result = compose(self.files, 'main.dts')
        self.assertEqual(result['links']['/witness']['peer'], '/soc/port@20')
        self.assertNotIn('other_only', result['labels'])

    def test_each_entry_has_new_label_scope(self):
        result = compose(self.files, 'alternate.dts')
        self.assertEqual(result['labels']['port0'], '/other/port@20')
        self.assertNotIn('/soc/port@20', result['nodes'])

    def test_duplicate_label_and_missing_reference_are_rejected(self):
        self.files['main.dts'].append({'op':'include', 'file':'alternate.dts'})
        with self.assertRaisesRegex(ValueError, 'duplicate label'):
            compose(self.files, 'main.dts')
        self.files['main.dts'].pop()
        self.files['main.dts'][0]['props']['peer'] = {'ref':'other_only'}
        with self.assertRaisesRegex(ValueError, 'unresolved reference'):
            compose(self.files, 'main.dts')

    def test_order_is_semantic(self):
        first = copy.deepcopy(self.files)
        first['main.dts'][1:3] = list(reversed(first['main.dts'][1:3]))
        with self.assertRaisesRegex(ValueError, 'edit target not yet known'):
            compose(first, 'main.dts')
        second = copy.deepcopy(self.files)
        second['main.dts'].append({'op':'edit','label':'port0','props':{'status':'okay'}})
        self.assertEqual(compose(second, 'main.dts')['nodes']['/soc/port@20']['props']['status'], 'okay')

    def test_missing_include_and_cycles_are_rejected(self):
        for name in ('not-there.dtsi', 'main.dts'):
            data = copy.deepcopy(self.files)
            data['main.dts'].append({'op':'include','file':name})
            with self.subTest(name=name), self.assertRaises(ValueError):
                compose(data, 'main.dts')
