import unittest
from replay import compare, fixtures, identity

class ReplayTest(unittest.TestCase):
    def test_cases(self):
        expected = {
            "baseline": (6, "synthetic-chain-witnessed"),
            "wrong_bundle": (0, "plan-mismatch"),
            "mixed_round": (0, "run-mismatch"),
            "early_missing": (2, "expected:entry-observed"),
            "service_missing": (5, "missing:ready"),
            "root_failed": (4, "reported-failure:root-observed"),
            "service_wrong_source": (5, "wrong-source:ready"),
            "truncated_after_ready": (6, "capture-incomplete"),
            "duplicate_number": (0, "sequence-error"),
            "extra_stage": (6, "unexpected-tail"),
        }
        cases = fixtures()
        self.assertEqual(set(cases), set(expected))
        for name, wanted in expected.items():
            with self.subTest(name=name):
                item = cases[name]
                self.assertEqual(compare(item["plan"], item["capture"]), wanted)

    def test_identity_ignores_key_order_only(self):
        plan = fixtures()["baseline"]["plan"]
        self.assertEqual(identity(plan), identity(dict(reversed(list(plan.items())))))
        edited = dict(plan, kernel="other")
        self.assertNotEqual(identity(plan), identity(edited))
