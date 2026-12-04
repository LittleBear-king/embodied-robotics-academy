import hashlib
import unittest
from fit_report import assess, load_bundle


class FitReportTest(unittest.TestCase):
    def setUp(self):
        self.candidate, self.reference, self.target, self.payloads = load_bundle()

    def states(self):
        report = assess(self.candidate, self.reference, self.target, self.payloads)
        return report['self'], report['reference'], report['target']

    def test_three_checks_have_distinct_results(self):
        self.assertEqual(self.states(), ('match', 'match', 'match'))

    def test_payload_change_breaks_candidate_claim(self):
        self.payloads['kernel'] += b'changed'
        self.assertEqual(self.states(), ('mismatch', 'mismatch', 'match'))

    def test_consistent_alternate_sample_is_not_reference_match(self):
        self.payloads['tree'] = b'independent synthetic sample B\n'
        self.candidate['digests']['tree'] = hashlib.sha256(self.payloads['tree']).hexdigest()
        self.assertEqual(self.states(), ('match', 'mismatch', 'match'))

    def test_valid_release_is_not_suitable_for_all_targets(self):
        self.target['revision'] = 'beta'
        self.assertEqual(self.states(), ('match', 'match', 'mismatch'))

    def test_missing_independent_evidence_remains_unverified(self):
        self.reference = None
        self.target = None
        self.assertEqual(self.states(), ('match', 'unverified', 'unverified'))

    def test_configuration_binding_and_schema(self):
        self.candidate['configuration'] = 'other-classroom-config'
        self.assertEqual(self.states(), ('match', 'mismatch', 'match'))
        self.candidate['digests']['another-role'] = '0' * 64
        with self.assertRaises(ValueError):
            self.states()
