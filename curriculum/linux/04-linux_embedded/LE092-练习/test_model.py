import json
import unittest
from itertools import combinations, product
from pathlib import Path

from model import analyze

SUPPORT = {
  "early":{"E1":set("ab"),"E2":set("cd")},
  "kernel":{"K1":set("a"),"K2":set("bcd")},
  "root":{"R1":set("a"),"R2":set("bc"),"R3":set("d")},
}


def card(observations):
    return {"id":"oracle","run":"t","observations":observations}


class Evidence(unittest.TestCase):
    def test_fixed(self):
        cards = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        out = [analyze(row) for row in cards]
        self.assertEqual([r["candidates"] for r in out],[list(x) for x in ("c","bc","d","bc","bc","","abcd")])
        self.assertEqual([r["stages"]["early"]["status"] for r in out],
            ["witnessed","undetermined","catalog-inferred","undetermined",
             "undetermined","inconsistent","undetermined"])
        self.assertEqual(out[3]["skipped"],[{"index":0,"reasons":["different-run"]}])
        self.assertEqual(out[4]["skipped"],[{"index":0,"reasons":["non-witness"]}])
        self.assertEqual([r["complete_direct_coverage"] for r in out], [True] + [False]*6)

    def test_set_intersection_oracle(self):
        labels = [(s,l) for s,sp in SUPPORT.items() for l in sp]
        checked = 0
        for n in range(len(labels) + 1):
            for witnesses in combinations(labels,n):
                chosen = set.intersection(set("abcd"), *(SUPPORT[s][l] for s,l in witnesses))
                row = analyze(card([["t",s,l,"witness"] for s,l in witnesses]))
                self.assertEqual(row["candidates"], sorted(chosen))
                for stage, tokens in SUPPORT.items():
                    possible = [l for l,support in tokens.items() if chosen & support]
                    seen = [l for s,l in witnesses if s == stage]
                    status = ("inconsistent" if not chosen else "witnessed" if seen else
                              "catalog-inferred" if len(possible)==1 else "undetermined")
                    self.assertEqual(row["stages"][stage], {"status":status, "possible":possible,"observed":seen})
                self.assertEqual(row["complete_direct_coverage"],
                                 bool(chosen) and len({s for s,_ in witnesses}) == 3)
                self.assertIs(row["permits_real_action"], False)
                checked += 1
        self.assertEqual(checked,128)

    def test_admissibility(self):
        for run,role in product(("t","old"),("witness","claim")):
            result = analyze(card([[run,"early","E2",role],["t","root","R2","witness"]]))
            self.assertEqual(result["candidates"], list("c" if (run,role)==("t","witness") else "bc"))
            self.assertIs(result["complete_direct_coverage"],False)

    def test_shape_and_duplicate_vote(self):
        for obs in ((["t","early","E3","witness"],), [["t","root","E1","witness"]],
                    [["t","root","R2","casual"]], [["t","early","E1"]]):
            with self.subTest(obs=obs), self.assertRaises(ValueError):
                analyze(card(obs))
        obs = ["t","root","R2","witness"]
        self.assertEqual(analyze(card([obs])),analyze(card([obs,obs])))
