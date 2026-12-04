import unittest
from kread import audit, evaluate, load, values


class KconfigTests(unittest.TestCase):
    def setUp(self):
        self.docs = load()

    def test_limit_is_not_request_or_default(self):
        self.assertEqual(evaluate(values(self.docs['request.txt'])),
                         {'ceiling': 'm', 'request': 'y', 'effective': 'm', 'expected': 'module'})

    def test_false_dependency_blocks(self):
        self.assertEqual(evaluate({'PAPER_BUS': 'n', 'PAPER_METER': 'y'})['effective'], 'n')

    def test_default_and_explicit_no_are_different(self):
        self.assertEqual(evaluate({'PAPER_BUS': 'y'})['effective'], 'm')
        self.assertEqual(evaluate({'PAPER_BUS': 'y', 'PAPER_METER': 'n'})['effective'], 'n')

    def test_builtin_mapping(self):
        self.assertEqual(evaluate({'PAPER_BUS': 'y', 'PAPER_METER': 'y'})['expected'], 'builtin')

    def test_valid_local_binding(self):
        self.assertEqual(audit(self.docs), 'manifest-consistent:module-inventory-only')

    def test_same_release_different_source_bytes(self):
        self.docs['Kconfig.paper.txt'] += b'\n'
        self.assertEqual(audit(self.docs), 'fingerprint-mismatch:Kconfig.paper.txt')

    def test_config_or_inventory_transplant(self):
        for name in ('resolved.txt', 'artifact.txt'):
            data = self.docs.copy()
            data[name] += b'\n'
            self.assertEqual(audit(data), 'fingerprint-mismatch:' + name)

    def test_matching_digests_do_not_repair_inconsistent_state(self):
        import hashlib
        import json
        replacement = b'CONFIG_PAPER_BUS=m\nCONFIG_PAPER_METER=y\n'
        m = json.loads(self.docs['manifest.json'])
        m['sha256']['resolved.txt'] = hashlib.sha256(replacement).hexdigest()
        self.docs['manifest.json'] = json.dumps(m).encode()
        self.docs['resolved.txt'] = replacement
        self.assertEqual(audit(self.docs), 'resolved-mismatch')

    def test_reject_non_stub_line(self):
        with self.assertRaisesRegex(ValueError, 'unsupported-config-line'):
            values(b'CONFIG_PAPER_BUS=m\nI AM NOT A CONFIG\n')
