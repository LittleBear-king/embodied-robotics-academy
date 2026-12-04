import unittest
from reconcile import audit, load


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.p, self.files = load()

    def report(self):
        return audit(self.p,self.files)

    def test_baseline_and_exclusion(self):
        x = self.report()
        self.assertEqual(x['result'],'paper-package-aligned-only')
        self.assertEqual(x['excluded'],['R04'])

    def test_same_release_wrong_document_source(self):
        self.p['document']['source'] = 'different'
        self.assertEqual(self.report()['result'],'document-out-of-scope')

    def test_cross_window_cannot_replace_current_evidence(self):
        del self.p['records'][2]
        self.assertEqual(self.report()['rows'][2][1],'missing-evidence')

    def test_wrong_category_not_accepted(self):
        self.p['records'][2][8] = 'static-record'
        self.assertEqual(self.report()['rows'][2][1],'missing-evidence')

    def test_mismatch_in_current_window_is_conflict(self):
        self.p['records'][2][-1] = 'user'
        self.assertEqual(self.report()['rows'][2][1],'conflict')

    def test_duplicate_is_ambiguous(self):
        self.p['records'].append(self.p['records'][2][:])
        self.assertEqual(self.report()['rows'][2][1],'ambiguous')

    def test_swap_or_missing_artifact(self):
        self.files['config'] += b'\n'
        self.assertEqual(self.report()['result'],'artifact-mismatch:config')
        del self.files['config']
        self.assertEqual(self.report()['result'],'missing-artifact:config')

    def test_each_bound_artifact_key_prevents_join(self):
        for field in (4, 5):
            p, files = load()
            p['records'][2][field] = 'other'
            self.assertEqual(audit(p,files)['rows'][2][1],'missing-evidence')

    def test_missing_claim(self):
        del self.p['document']['claims']['irq-resume']
        self.assertEqual(self.report()['rows'][2][1],'missing-claim')
