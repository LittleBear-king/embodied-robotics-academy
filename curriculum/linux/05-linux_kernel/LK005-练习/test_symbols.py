import unittest
import zlib
from symbols import manifest, match, parse_link, verify


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.config = b'{"release":"r","source":"s","recipe":"v","mark":65}'
        self.debug = b'fiction fixture'
        self.prefix = b'paper.debug\0'
        self.link = self.prefix + zlib.crc32(self.debug).to_bytes(4, 'little')

    def test_alignment_and_endianness(self):
        for order in ('little', 'big'):
            link = b'x\0\0\0' + (1234).to_bytes(4, order)
            self.assertEqual(parse_link(link, order), ('x', 1234))

    def test_correct_match(self):
        self.assertEqual(match(self.link, 'little', 'paper.debug', self.debug),
                         'debuglink-match-only')

    def test_matching_name_is_insufficient(self):
        self.assertEqual(match(self.link, 'little', 'paper.debug', self.debug+b'X'),
                         'crc-mismatch')

    def test_matching_data_with_wrong_name(self):
        self.assertEqual(match(self.link, 'little', 'other.debug', self.debug),
                         'name-mismatch')

    def test_truncated_or_bad_padding(self):
        for blob in (self.link[:-1], b'x\0X\0' + b'\0'*4):
            with self.assertRaises(ValueError):
                parse_link(blob, 'little')

    def test_manifest_binds_main_and_debug_separately(self):
        m = manifest(self.config, main=b'main', debug=self.debug)
        self.assertEqual(verify(m, self.config, main=b'main', debug=self.debug), 'manifest-match-only')
        self.assertEqual(verify(m, self.config, main=b'main', debug=self.debug+b'X'), 'manifest-mismatch')
        self.assertEqual(verify(m, self.config, main=b'other', debug=self.debug), 'manifest-mismatch')

    def test_same_release_changed_configuration(self):
        m = manifest(self.config, main=b'main', debug=self.debug)
        self.assertEqual(verify(m, self.config.replace(b'65', b'66'), main=b'main', debug=self.debug),
                         'manifest-mismatch')
