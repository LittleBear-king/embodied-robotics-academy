import unittest
from cells import decode, load_map


class CellsTest(unittest.TestCase):
    def setUp(self):
        self.data = load_map()

    def node(self, path):
        return next(node for node in self.data['nodes'] if node['path'] == path)

    def results(self):
        return decode(self.data)

    def test_groups_and_big_endian_composition(self):
        row = self.results()['/host/buffer@100000400']
        self.assertEqual(row['widths'], (2, 1))
        self.assertEqual(row['entries'], ((0x100000400, 0x80, 0x100000480),
                                          (0x100001000, 0, 0x100001000)))

    def test_reg_of_bus_uses_parent_and_absent_size_not_zero(self):
        rows = self.results()
        self.assertEqual(rows['/host/channel@100001800']['widths'], (2, 1))
        node = rows['/host/channel@100001800/sensor@2a']
        self.assertEqual(node['widths'], (1, 0))
        self.assertEqual(node['entries'], ((0x2a, None, None),))

    def test_finite_width_exclusive_endpoint(self):
        self.assertEqual(self.results()['/narrow/last@ffffffff']['entries'],
                         ((0xffffffff, 1, 0x100000000),))
        self.node('/narrow/last@ffffffff')['reg_hex'] = 'ffffffff00000002'
        with self.assertRaisesRegex(ValueError, 'outside encoded width'):
            self.results()

    def test_partial_cell_and_partial_group_are_rejected(self):
        node = self.node('/host/buffer@100000400')
        original = node['reg_hex']
        for trim, error in ((2, 'partial cell'), (8, 'partial group')):
            node['reg_hex'] = original[:-trim]
            with self.subTest(trim=trim), self.assertRaisesRegex(ValueError, error):
                self.results()

    def test_parent_not_grandparent_and_bad_counts(self):
        item = '/host/channel@100001800'
        del self.data['buses'][item]
        with self.assertRaisesRegex(ValueError, 'direct parent'):
            self.results()
        self.data = load_map()
        self.data['buses']['/host']['size_cells'] = -1
        with self.assertRaisesRegex(ValueError, 'unsupported cell counts'):
            self.results()

    def test_declared_windows_not_system_addresses(self):
        self.node('/host/buffer@100000400')['reg_hex'] = '0000000100001fff00000002'
        with self.assertRaisesRegex(ValueError, 'outside classroom window'):
            self.results()

    def test_length_can_use_two_cells_independent_of_value(self):
        self.data['buses']['/wide'] = {'address_cells': 2, 'size_cells': 2}
        self.data['nodes'].append({'path': '/wide/block@20',
                                   'reg_hex': '00000000000000200000000100000002'})
        row = self.results()['/wide/block@20']
        self.assertEqual(row['entries'], ((0x20, 0x100000002, 0x100000022),))
