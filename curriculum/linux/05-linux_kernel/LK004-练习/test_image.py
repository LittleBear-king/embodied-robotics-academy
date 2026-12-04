import unittest
from image import audit, elf_kind, expected, make_record


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.config = b'{"identity":["r","s","t","b"],"extra":true}'
        self.parent = b'fixture-parent'
        self.image = b'PAPRNOTE'
        self.record = make_record(self.config, self.parent, self.image)

    def test_format_classification(self):
        self.assertEqual(elf_kind(b'\x7fELF\x02\x01' + b'\0' * 10 + b'\x01\x00'),
                         'relocatable-header')
        self.assertEqual(elf_kind(self.image), 'not-elf')

    def test_model_changes_with_configuration(self):
        self.assertEqual(expected(self.config), b'PAPRNOTE')
        self.assertEqual(expected(self.config.replace(b'true', b'false')), b'PAPR')

    def test_byte_receipt(self):
        self.assertEqual(audit(self.record, self.config, self.parent, self.image),
                         'derived-payload-consistent-only')

    def test_wrong_batch(self):
        changed = self.config.replace(b'"b"', b'"c"')
        self.assertEqual(audit(self.record, changed, self.parent, self.image),
                         'identity-mismatch')

    def test_swapped_config_parent_or_payload(self):
        for c, p, i, failure in [
            (self.config+b' ', self.parent, self.image, 'config'),
            (self.config, self.parent+b'X', self.image, 'parent'),
            (self.config, self.parent, self.image+b'X', 'payload'),
        ]:
            with self.subTest(failure=failure):
                self.assertEqual(audit(self.record, c, p, i), 'digest-mismatch:'+failure)

    def test_fingerprints_alone_do_not_make_payload_semantic(self):
        i = b'NOTEPAPR'
        self.assertEqual(audit(make_record(self.config, self.parent, i),
                               self.config, self.parent, i), 'payload-model-mismatch')
