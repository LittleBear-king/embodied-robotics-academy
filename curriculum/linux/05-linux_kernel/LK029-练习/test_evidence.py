import unittest
from evidence import fixtures, review

class EvidenceTest(unittest.TestCase):
    def test_cases(self):
        expected = {
            "full":("target-chain-observed",True,0),
            "pressure_only":("pressure-only",True,0),
            "exit_only":("exit-without-attribution",False,0),
            "domain_other_actor":("domain-report-only",True,0),
            "wrong_scope":("domain-report-only",True,1),
            "wrong_boot":("domain-report-only",True,1),
            "wrong_episode":("domain-report-only",True,1),
            "bad_order":("bad-order",True,0),
            "duplicate":("ambiguous",True,0),
            "victim_only":("victim-report-only",False,0),
            "no_evidence":("no-matching-evidence",False,0),
        }
        data=fixtures()
        self.assertEqual(set(data),set(expected))
        for name,case in data.items():
            with self.subTest(name=name):
                self.assertEqual(review(case),expected[name])

    def test_row_presentation_order_is_not_event_order(self):
        case=fixtures()["full"]
        self.assertEqual(review(case),review(dict(case, rows=list(reversed(case["rows"])))))
