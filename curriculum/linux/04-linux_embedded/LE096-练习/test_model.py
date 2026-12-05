import json
import unittest
from itertools import combinations,product
from pathlib import Path

from model import gate

NAMES = ("build","check","test")
VALID = [([s,"A","P","owner",v]) for s in NAMES for v in ("pass","fail")]
RULE = {frozenset():"missing",frozenset({"pass"}):"pass",frozenset({"fail"}):"fail",
        frozenset({"pass","fail"}):"conflict"}


class Gate(unittest.TestCase):
    def test_fixed(self):
        cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        results = [gate(rows) for rows in cases]
        self.assertEqual([r["overall"] for r in results],
            ["paper-qualified","pending","pending","blocked","conflict","pending","pending"])
        self.assertEqual(results[1]["excluded"],[[2,["different-subject"]]])
        self.assertEqual(results[2]["excluded"],[[1,["different-policy"]],[2,["wrong-source"]]])
        self.assertEqual(results[4]["stages"],{"build":"conflict","check":"missing","test":"fail"})
        self.assertEqual(results[5]["excluded"],[[2,["not-executed"]]])

    def test_independent_subsets(self):
        for n in range(7):
            for subset in combinations(VALID,n):
                states = {name:RULE[frozenset(c[4] for c in subset if c[0]==name)] for name in NAMES}
                # Probative rank is determined independently by max, not by per-stage bit fields.
                precedence = {"pass":0,"missing":1,"fail":2,"conflict":3}
                labels = ("paper-qualified","pending","blocked","conflict")
                expected = labels[max(map(precedence.get,states.values()))]
                got = gate(list(subset))
                self.assertEqual(got["stages"],states)
                self.assertEqual(got["overall"],expected)
                self.assertEqual(got,gate(list(subset)*2))
                self.assertEqual(got["physical_validation"],"not-run")
                self.assertIs(got["permits_real_action"],False)

    def test_binding_projection(self):
        checked = 0
        for subject,policy,obj,rule,source,verdict,stage in product(("A","B"),("P","Q"),
                ("A","B"),("P","Q"),("owner","guest"),("pass","fail","skipped"),NAMES):
            candidate = [stage,obj,rule,source,verdict]
            reasons = [reason for condition,reason in zip(
                [obj==subject,rule==policy,source=="owner",verdict!="skipped"],
                ["different-subject","different-policy","wrong-source","not-executed"]) if not condition]
            out = gate([candidate],subject,policy)
            self.assertEqual(out["excluded"],[[0,reasons]] if reasons else [])
            self.assertEqual(out["stages"][stage],"missing" if reasons else verdict)
            checked += 1
        self.assertEqual(checked,288)

    def test_schema_and_order(self):
        for rows in ([["picture","A","P","owner","pass"]],[["build","C","P","owner","pass"]],
                     [["build","A","P","owner","waiting"]], [None], {"build":"pass"}):
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                gate(rows)
        self.assertEqual(gate(VALID),gate(VALID[::-1]))
