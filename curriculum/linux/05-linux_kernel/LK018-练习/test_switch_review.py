import unittest
from switch_review import cases, review

class SwitchTests(unittest.TestCase):
    def test_evidence_contract(self):
        expected = {
            "good": (5, "-", "witnessed"),
            "not_prepared": (1, "prepare", "missing"),
            "switch_failed": (2, "switch", "reported-failure"),
            "request_only": (2, "switch", "missing"),
            "preparation_failed": (1, "prepare", "reported-failure"),
            "old_root": (3, "observe-root", "identity-mismatch"),
            "foreign_view": (3, "observe-root", "identity-mismatch"),
            "foreign_round": (3, "observe-root", "missing"),
            "no_service": (4, "observe-service", "missing"),
            "out_of_order": (3, "observe-root", "out-of-order"),
            "ambiguous": (3, "observe-root", "ambiguous"),
        }
        fixtures = cases()
        self.assertEqual(set(expected), set(fixtures))
        for name, wanted in expected.items():
            with self.subTest(name=name):
                verified, stage, status = review(fixtures[name])
                self.assertEqual((len(verified), stage, status), wanted)
