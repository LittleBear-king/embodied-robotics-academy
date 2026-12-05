import json
import unittest
from itertools import product
from pathlib import Path

from model import review

SYMBOLS = ("baseline","boundary","identity","function","tick","hazard","invalid")
LANGUAGE = ("baseline","boundary","identity","function")


def reference(scope,k,cards):
    if scope != "approved":
        return ("stop-scope",0,())
    failures = []
    for i in range(1,min(len(cards),k)+1):
        sequence = cards[:i]
        raw = sequence[-1]
        witnesses = tuple(x for x in sequence if x in LANGUAGE)
        hypotheses = [LANGUAGE[:j] for j in range(5)]
        if raw == "hazard":
            failures.append((i,0,"stop-safety"))
        if raw == "invalid":
            failures.append((i,1,"stop-evidence"))
        if witnesses not in hypotheses:
            failures.append((i,2,"stop-order"))
        if witnesses == LANGUAGE:
            failures.append((i,3,"paper-complete"))
    if k <= len(cards):
        failures.append((k,4,"stop-budget"))
    failures.append((len(cards),5,"paper-incomplete"))
    i,_,status = min(failures)
    witnesses = tuple(c for c in cards[:i] if c in LANGUAGE)
    return status,i,witnesses[:-1] if status == "stop-order" else witnesses


class PaperStops(unittest.TestCase):
    def test_frozen(self):
        cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        rr = [review(c) for c in cases]
        self.assertEqual([(r["decision"],r["consumed"]) for r in rr], [
            ("paper-complete",4),("stop-budget",4),("stop-safety",4),("stop-evidence",3),
            ("stop-order",2),("stop-scope",0),("paper-incomplete",2),("stop-budget",0),
            ("paper-complete",4)])
        self.assertEqual(rr[8]["unused_symbols"],1)
        self.assertTrue(all(r["actual_trial"]=="not-run" and r["permits_real_action"] is False for r in rr))

    def test_independent_earliest_prefix(self):
        checked = 0
        for scope,k in product(("approved","unknown","denied"),range(6)):
            for n in range(5):
                for cards in product(SYMBOLS,repeat=n):
                    got = review({"scope":scope,"budget":k,"stream":list(cards)})
                    self.assertEqual((got["decision"],got["consumed"],tuple(got["witnessed"])),
                                     reference(scope,k,cards))
                    self.assertEqual(got["unused_symbols"],len(cards)-got["consumed"])
                    self.assertEqual(got["actual_trial"],"not-run")
                    self.assertIs(got["permits_real_action"],False)
                    checked += 1
        self.assertEqual(checked,50418)

    def test_hazard_not_erased_and_complete_at_cutoff(self):
        success = ["baseline","boundary","identity","function"]
        for n in range(4):
            cards = success[:n]+["hazard"]+success[n:]
            self.assertEqual(review({"scope":"approved","budget":9,"stream":cards})["decision"],"stop-safety")
        self.assertEqual(review({"scope":"approved","budget":4,"stream":success})["decision"],"paper-complete")

    def test_shape(self):
        valid = {"scope":"approved","budget":4,"stream":["baseline"]}
        for extra in ({"scope":"maybe"},{"budget":True},{"budget":10},{"stream":["physical"]},{"stream":None}):
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                review({**valid,**extra})
