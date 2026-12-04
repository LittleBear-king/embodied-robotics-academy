import unittest
from stamp import audit, load, stamp_for


class StampTests(unittest.TestCase):
    def setUp(self):
        self.packet, self.docs = load()

    def check(self, name):
        return audit(self.packet, name, self.docs[name])

    def test_matching_stays_metadata_only(self):
        self.assertEqual(self.check('matching'), 'paper-metadata-consistent-only')

    def test_same_release_profile_mismatch(self):
        self.assertEqual(self.check('stamp-mismatch'), 'stamp-mismatch')

    def test_same_stamp_symbol_difference(self):
        self.assertEqual(self.check('symbol-mismatch'), 'symbol-version-mismatch:paper_sample')

    def test_absence_not_mismatch(self):
        self.assertEqual(self.check('missing-symbol'), 'missing-import:paper_ready')
        self.assertEqual(self.check('unstamped'), 'missing-stamp')

    def test_same_release_other_source_or_batch(self):
        for index in (1, 3):
            data, docs = load()
            data['inventory']['matching']['identity'][index] = 'other'
            self.assertEqual(audit(data, 'matching', docs['matching']), 'identity-mismatch')

    def test_artifact_swap_detected_before_semantics(self):
        self.assertEqual(audit(self.packet, 'matching', self.docs['symbol-mismatch']),
                         'artifact-digest-mismatch')

    def test_reference_missing_is_not_crc_difference(self):
        del self.packet['reference']['exports']['paper_ready']
        self.assertEqual(self.check('matching'), 'missing-reference:paper_ready')

    def test_disabled_versions_are_not_certified(self):
        self.assertEqual(stamp_for('paper-6', {'threads':True,'versions':False}),
                         'paper-6|threads')
