import unittest
from binding import case_key, diagnose, load, observations


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.doc = load()
        self.rows = observations(self.doc)

    def check(self, name):
        return diagnose(self.rows, case_key(self.doc, name))

    def test_description_is_not_device(self):
        self.assertEqual(self.check('node-only'), ['missing:device', []])

    def test_no_candidate_and_id_miss_differ(self):
        self.assertEqual(self.check('no-candidate')[0], 'driver-unavailable')
        self.assertEqual(self.check('id-miss')[0], 'match-rejected')

    def test_wait_and_init_error_differ(self):
        self.assertEqual(self.check('waiting')[0], 'dependency-waiting')
        self.assertEqual(self.check('init-error')[0], 'init-failed')

    def test_binding_receipt_required(self):
        self.assertEqual(self.check('unconfirmed')[0], 'missing:binding')
        self.assertEqual(self.check('confirmed')[0], 'binding-confirmed')

    def test_conflict_blocks_later_reasoning(self):
        self.assertEqual(self.check('ambiguous'), ['ambiguous:match', ['device', 'driver']])

    def test_each_identity_field_rejects_foreign_evidence(self):
        key = case_key(self.doc, 'waiting')
        for index in range(len(key)):
            foreign = key[:]
            foreign[index] += '-other'
            self.assertEqual(diagnose([foreign + ['device', 'present']], key),
                             ['missing:device', []])

    def test_later_success_never_repairs_missing_stage(self):
        key = case_key(self.doc, 'confirmed')
        rows = [row for row in self.rows if row[:-2] != key or row[-2] != 'dependency']
        self.assertEqual(diagnose(rows, key),
                         ['missing:dependency', ['device', 'driver', 'match']])

    def test_unrecognized_status_not_treated_as_failure_cause(self):
        key = case_key(self.doc, 'node-only')
        self.assertEqual(diagnose([key + ['device', 'other']], key),
                         ['unknown:device', []])
