import unittest
from arch import audit, fixture, header, load, receipt


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.doc = load()
        self.data = fixture('64le/183/1')
        self.ref = receipt(self.doc, self.data)

    def test_all_header_cases(self):
        for name, (description, expected) in self.doc['cases'].items():
            data = fixture(description)
            with self.subTest(name=name):
                self.assertEqual(audit(self.doc, receipt(self.doc, data), data), expected)

    def test_endianness_decodes_numbers_before_comparison(self):
        self.assertEqual(header(fixture('64be/183/1')), [64,'big',183,1])

    def test_same_release_new_batch_does_not_join(self):
        self.doc['identity'][2] = 'other'
        self.assertEqual(audit(self.doc, self.ref, self.data), 'identity-mismatch')

    def test_compiler_target_change_does_not_join(self):
        self.doc['compiler'][2] = 'different'
        self.assertEqual(audit(self.doc, self.ref, self.data), 'compiler-mismatch')

    def test_claimed_target_change_does_not_join(self):
        self.doc['target'][2] = 62
        self.assertEqual(audit(self.doc, self.ref, self.data), 'target-mismatch')

    def test_swapped_bytes_stop_at_digest(self):
        self.assertEqual(audit(self.doc,self.ref,fixture('64le/62/1')), 'digest-mismatch')

    def test_truncated_and_unknown(self):
        for data, code in ((self.data[:19], 'unreadable-header-prefix'),
                           (self.data[:4]+b'\x03'+self.data[5:], 'unsupported-identification')):
            self.assertEqual(audit(self.doc,receipt(self.doc,data),data), code)
