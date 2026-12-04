import unittest
from provenance import assess, load_cases, parse


class EnvironmentTest(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_explicit_priority_and_same_value(self):
        result = assess(self.cases['complete'])
        self.assertEqual(result['projected']['profile'], ('session', 'review'))
        self.assertEqual(result['projected']['channel'], ('saved', 'blue'))
        self.assertEqual(result['projected']['label'], ('default', 'demo'))
        self.assertEqual(result['projected']['unchanged'], ('session', 'same'))
        self.assertEqual(result['differences'], ())

    def test_inert_values_and_empty_values(self):
        result = assess(self.cases['complete'])
        self.assertEqual(result['projected']['note'], ('session', 'literal ${profile}; note=tag'))
        self.assertEqual(result['projected']['hint'], ('session', ''))
        self.assertNotIn('gone', result['projected'])

    def test_rejected_import_does_not_partially_apply(self):
        result = assess(self.cases['invalid_import'])
        self.assertEqual(result['projected']['profile'], ('saved', 'stable'))
        self.assertNotIn('leaked', result['projected'])
        self.assertEqual(result['warnings'], ('session import rejected',))

    def test_unknown_saved_base_is_not_default(self):
        result = assess(self.cases['unknown_saved'])
        self.assertIsNone(result['projected'])
        self.assertEqual(result['observed']['profile'], 'factory')
        self.assertEqual(result['differences'], ('projection unavailable',))

    def test_rejected_saved_and_snapshot_disagreement(self):
        result = assess(self.cases['saved_rejected'])
        self.assertEqual(result['projected']['profile'], ('default', 'factory'))
        self.assertEqual(result['differences'], ('profile',))

    def test_key_validation_and_run_mismatch(self):
        for body in ['x=1\nx=2', 'bad line', 'two words=x', 'x=abc\x00']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse(body)
        item = self.cases['complete']
        item['snapshot']['run'] = 'some-other-run'
        with self.assertRaises(ValueError):
            assess(item)
