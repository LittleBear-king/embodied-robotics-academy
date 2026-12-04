import json
import unittest
from itertools import permutations,product
from model import FIXTURE,STAGES,assess,report
C=json.loads(FIXTURE.read_text())

class TimelineTests(unittest.TestCase):
    def test_publication_is_not_persistence(self):
        d=report()
        self.assertEqual([r["visible"] for r in d["prefixes"]],["old"]*4+["new"])
        self.assertIsNone(d["prefixes"][-1]["persistent_new"])
        self.assertTrue(d["full"]["persistent_new"])
        self.assertEqual(d["full"]["real_power_loss"],"not_tested")
    def test_mutants(self):
        d=report()
        for key in ("wrong_file","wrong_directory","stale"):
            self.assertEqual(d[key]["reason"],"identity")
        self.assertEqual(d["explicit"]["reason"],"explicit_error")
        self.assertEqual(d["missing"]["status"],"unknown")
        self.assertEqual(d["premature"]["reason"],"order")
        self.assertEqual(d["incomplete"]["reason"],"claimed_complete")
    def test_order_oracle(self):
        for rows in permutations(C["steps"]):
            positions={r[0]:i for i,r in enumerate(rows)}
            expected=all(positions[a]<positions[b] for a,b in zip(STAGES,STAGES[1:]))
            self.assertEqual(assess(C,rows,True)["status"]=="pass",expected)
    def test_status_oracle(self):
        eligible=set(product((True,None),repeat=5))
        for flags in product((True,False,None),repeat=5):
            rows=[(*r[:3],f) for r,f in zip(C["steps"],flags)]
            state="reject" if flags not in eligible else "pass" if flags==(True,)*5 else "unknown"
            self.assertEqual(assess(C,rows,True)["status"],state)
    def test_missing_rename_visibility(self):
        r=[list(x) for x in C["steps"]]
        r[3][3]=None
        self.assertIsNone(assess(C,r,True)["visible"])
    def test_no_extra_step(self):
        self.assertEqual(assess(C,C["steps"]+[C["steps"][1]],True)["reason"],"order")
