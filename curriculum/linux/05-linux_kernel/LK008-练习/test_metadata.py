import unittest
from metadata import audit, comparison, load, measure


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.m, self.blobs = load()

    def test_matches_reference_only(self):
        self.assertEqual(audit(self.m,self.blobs), [])

    def test_same_length_change_needs_digest(self):
        self.blobs['config'] = self.blobs['config'].replace(b'=n',b'=y')
        self.assertEqual(audit(self.m,self.blobs), ['digest-mismatch:config'])

    def test_role_swap_and_missing(self):
        self.blobs['source'], self.blobs['output'] = self.blobs['output'], self.blobs['source']
        self.assertEqual(audit(self.m,self.blobs), ['size-mismatch:source','size-mismatch:output'])
        del self.blobs['config']
        self.assertIn('missing-file:config',audit(self.m,self.blobs))

    def test_optional_provenance_does_not_change_basis(self):
        other, _ = load()
        other['provenance']['recorded_utc'] = '2031-01-02T03:04:05Z'
        other['identity']['batch'] = 'run-2'
        self.assertEqual(comparison(self.m,other), ['same-declared-inputs','same-output','different-run'])

    def test_same_output_does_not_erase_config_change(self):
        other, _ = load()
        other['files']['config'] = measure(b'changed')
        self.assertEqual(comparison(self.m,other),
                         ['different-declared-inputs','same-output','same-run'])

    def test_missing_metadata_not_equal(self):
        del self.m['inputs']['compiler']
        self.assertEqual(audit(self.m,self.blobs), ['missing-field:inputs.compiler'])
        with self.assertRaisesRegex(ValueError,'incomplete'):
            comparison(self.m,self.m)

    def test_wrong_schema(self):
        self.m['schema'] = 'paper-build/2'
        self.assertEqual(audit(self.m,self.blobs), ['unsupported-schema'])

    def test_same_inputs_different_output(self):
        other, _ = load()
        other['files']['output'] = measure(b'different')
        self.assertEqual(comparison(self.m,other),
                         ['same-declared-inputs','different-output','same-run'])
