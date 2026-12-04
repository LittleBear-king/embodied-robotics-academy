import unittest
from early import audit,load


class EarlyTests(unittest.TestCase):
    def setUp(self):
        self.d=load()

    def test_baseline(self):
        self.assertEqual(audit(self.d),'paper-entry-chain-only')

    def test_map_cannot_fill_missing_expansion(self):
        del self.d['rows'][1]
        self.assertEqual(audit(self.d),'missing:expand')

    def test_foreign_round_cannot_fill_map(self):
        self.d['rows'][2][0][-1]='round-2'
        self.assertEqual(audit(self.d),'missing:map')

    def test_map_boundary_is_half_open(self):
        self.d['rows'][2][-1]['from']=['window-scale',104,112]
        self.assertEqual(audit(self.d),'entry-not-covered')

    def test_address_namespaces_matter(self):
        self.d['rows'][2][-1]['to'][0]='window-scale'
        self.assertEqual(audit(self.d),'invalid-mapping-domain-or-span')

    def test_equal_length_but_wrong_destination(self):
        self.d['rows'][2][-1]['to'][1:]=[48,56]
        self.assertEqual(audit(self.d),'mapped-bytes-outside-expansion')

    def test_right_mapping_wrong_kind(self):
        self.d['rows'][2][-1]['kind']='inspect'
        self.assertEqual(audit(self.d),'mapping-kind-mismatch')

    def test_mapping_does_not_prove_transfer(self):
        self.d['rows'].pop()
        self.assertEqual(audit(self.d),'missing:enter')

    def test_order_conflict(self):
        self.d['rows'][2][2]=15
        self.assertEqual(audit(self.d),'order-conflict:map')
