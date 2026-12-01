import json
import unittest
from fixtures import DATA
from archive_gate import gate


class ArchiveGateTest(unittest.TestCase):
    def data(self):
        return json.loads(DATA)

    def test_optional_notice_not_an_authorization(self):
        r=gate(self.data()["whole"])
        self.assertEqual(r["status"],"paper_archive_eligible")
        self.assertTrue(r["optional_notices"])
        self.assertFalse(r["real_publication"])
        self.assertFalse(r["performed_publication"])

    def test_negative_must_actually_refuse(self):
        r=gate(self.data()["bad_negative"])
        self.assertEqual(r["reasons"],["required_evidence_failed:known_negative"])

    def test_missing_vs_failed_record(self):
        r=self.data()
        self.assertEqual(gate(r["missing_note"])["reasons"],["required_evidence_failed:recovery_note"])
        del r["whole"]["tests"]["recovery_note"]
        self.assertEqual(gate(r["whole"])["reasons"],["required_evidence_missing:recovery_note"])

    def test_hash_cannot_be_ignored_or_authorize_other_scope(self):
        r=self.data()
        self.assertEqual(gate(r["mismatch"])["reasons"],["artifact_identity_mismatch"])
        self.assertEqual(gate(r["wrong_use"])["reasons"],["outside_allowed_paper_use"])

    def test_mandatory_issues_and_multiple_refusal_reasons(self):
        x=self.data()["open_issue"]
        x["tests"]["nominal"]="bad"
        self.assertEqual(gate(x)["reasons"],["required_evidence_failed:nominal",
                                             "unresolved_mandatory:scope not resolved"])

    def test_bad_scope_or_extra_quality_key(self):
        x=self.data()["whole"]
        x["scope"]="production"
        with self.assertRaises(ValueError):
            gate(x)
        x=self.data()["whole"]
        x["tests"]["bypass"]="true"
        with self.assertRaises(ValueError):
            gate(x)
