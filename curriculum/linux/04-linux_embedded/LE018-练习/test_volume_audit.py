import copy
import unittest
from volume_audit import resolve, load_inventory


class RootChoiceTest(unittest.TestCase):
    def setUp(self):
        self.volumes, self.scenarios = load_inventory()

    def test_two_same_labels_remain_ambiguous(self):
        row = resolve(self.volumes, 'LABEL=EDGEROOT', 'later')
        self.assertEqual(row['state'], 'ambiguous')
        self.assertEqual(row['visible'], ('unit-a', 'unit-b'))
        self.assertEqual(resolve(list(reversed(self.volumes)), 'LABEL=EDGEROOT', 'later'), row)

    def test_known_absent_in_scope_differs_from_unknown(self):
        row = resolve(self.volumes, 'LABEL=EDGEROOT', 'early')
        self.assertEqual((row['state'], row['invisible']), ('unique-in-snapshot', ('unit-b',)))
        self.assertEqual(resolve(self.volumes, 'LABEL=EDGEROOT', 'partial')['state'], 'unresolved')

    def test_filesystem_and_partition_namespaces(self):
        row = resolve(self.volumes, 'PARTLABEL=EDGEROOT', 'later')
        self.assertEqual(row['visible'], ('unit-c',))
        self.assertEqual(resolve(self.volumes, 'PARTUUID=part-b', 'later')['visible'], ('unit-b',))
        self.assertEqual(resolve(self.volumes, 'UUID=fs-b', 'later')['visible'], ('unit-b',))

    def test_no_label_in_complete_snapshot(self):
        self.assertEqual(resolve(self.volumes, 'LABEL=ABSENT', 'later')['state'], 'not-found-in-snapshot')

    def test_cloned_identifier_is_not_uniqueness_proof(self):
        items = copy.deepcopy(self.volumes)
        items[1]['UUID'] = items[0]['UUID']
        self.assertEqual(resolve(items, 'UUID=fs-a', 'later')['state'], 'ambiguous')

    def test_unsupported_input_is_rejected(self):
        for selector in ('EDGEROOT', 'PATH=EDGEROOT', 'LABEL=', 'LABEL=EDGEROOT\n'):
            with self.subTest(selector=selector), self.assertRaises(ValueError):
                resolve(self.volumes, selector, 'later')
        with self.assertRaises(ValueError):
            resolve(self.volumes, 'LABEL=EDGEROOT', 'no-snapshot')
