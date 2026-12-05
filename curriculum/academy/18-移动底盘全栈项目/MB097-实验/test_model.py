import json
from fractions import Fraction
from itertools import product
import unittest
from model import contrasts, classify, fixture, report, unique_object

def independent(rows):
    n = len(rows)
    flattened = [value for row in rows for value in row]
    observed = {}
    for f in product(*[(0,1) if x is None else (x,) for x in flattened]):
        r0,r1,c0,c1 = [Fraction(sum(f[i::4]),n) for i in range(4)]
        low,high,ref,cand = c0-r0,c1-r1,r1-r0,c1-c0
        pkg = c1-r0
        if pkg != low+cand or pkg != ref+high:
            raise RuntimeError("oracle invariant")
        for k,v in zip(("algorithm_low","algorithm_high","budget_reference","budget_candidate",
                        "interaction","package","algorithm_equal","budget_equal"),
                       (low,high,ref,cand,cand-ref,pkg,(low+high)/2,(ref+cand)/2)):
            observed.setdefault(k,[]).append(v)
    return {k:[str(min(v)),str(max(v))] for k,v in observed.items()}

class Tests(unittest.TestCase):
    def test_all_two_card_models(self):
        for f in product((None,0,1),repeat=8):
            rows = [f[:4],f[4:]]
            self.assertEqual(contrasts(rows),independent(rows),f)

    def test_fixture_and_one_tick(self):
        raw = fixture()
        got = report(raw)
        hand = [(0,0,0,1),(0,1,1,1),(1,0,1,1),(0,None,0,1)]
        self.assertEqual(got["effects"],independent(hand))
        self.assertEqual(got["effects"]["package"],["3/4","3/4"])
        self.assertEqual(got["effects"]["interaction"],["1/4","1/2"])
        self.assertEqual(got["unknown"],[["d",1]])
        self.assertEqual(got["labels"][0]["over_budget"],2)
        raw["cards"]["a"][3][1] += 1
        self.assertEqual(report(raw)["effects"]["interaction"],["0","1/4"])
        raw = fixture()
        raw["cards"]["d"][1] = ["valid",8]
        self.assertEqual(report(raw)["effects"]["budget_reference"],["1/4","1/4"])
        self.assertEqual(report(raw)["effects"]["package"],["3/4","3/4"])

    def test_identity_fields_and_boundaries(self):
        self.assertEqual(classify(("valid",8),8),(1,"success"))
        self.assertEqual(classify(("valid",9),8),(0,"over_budget"))
        self.assertEqual(classify(("invalid",8),8),(0,"invalid_output"))
        self.assertEqual(classify(("missing",None),8),(None,"unknown"))
        with self.assertRaises(ValueError):
            classify(("missing",8),8)
        with self.assertRaises(ValueError):
            json.loads('{"a": 1, "a": 2}',object_pairs_hook=unique_object)
        with self.assertRaises(ValueError):
            report({"budgets":[8,4],"cards":{}})
        with self.assertRaises(ValueError):
            report({"budgets":[4,8],"cards":{"a":[["valid",4]]}})
