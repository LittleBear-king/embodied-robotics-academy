from itertools import product
import unittest
from model import GATES,evaluate,fixture,records

class LayerChecks(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]
        self.all=records(self.c,self.f["examples"]["install-evidence"])

    def test_fixed_frontiers(self):
        expected={
          "download-only":"authorized","matched-not-authorized":"authorized",
          "wrong-target":"compatible","ready-to-install":"committed",
          "committed-but-unread":"readback","install-evidence":None
        }
        for k,v in self.f["examples"].items():
            q=evaluate(self.c,records(self.c,v))
            self.assertEqual((q["next_gate"],q["boot"],q["business"]),(expected[k],"not-tested","not-tested"))

    def test_independent_prefix_grid(self):
        for xs in product([True,False,None],repeat=len(GATES)):
            candidates=[i for i in range(len(GATES)+1) if xs[:i]==(True,)*i]
            boundary=max(candidates)
            got=evaluate(self.c,records(self.c,dict(zip(GATES,xs))))
            self.assertEqual(got["next_gate"],None if boundary==len(GATES) else GATES[boundary])
            self.assertEqual(got["business"],"not-tested")

    def test_wrong_scope_attribute(self):
        for k in ("target","manifest","delivery","package"):
            r=evaluate(self.c,[*self.all[:-1],self.all[-1]|{k:"other"}])
            self.assertEqual((r["next_gate"],r["ignored"]),("readback",1))

    def test_readback_must_not_be_self_report(self):
        r=evaluate(self.c,[*self.all[:-1],self.all[-1]|dict(independent=False)])
        self.assertEqual(r["next_gate"],"readback")
        self.assertEqual(r["facts"]["committed"],"yes")

    def test_conflict(self):
        bad=self.all[1]|dict(value=False)
        for rs in (self.all+[bad],[bad]+self.all):
            r=evaluate(self.c,rs)
            self.assertEqual((r["next_gate"],r["facts"]["authorized"]),("authorized","conflicting"))

    def test_typed_and_no_late_compensation(self):
        r=evaluate(self.c,[self.all[0]|dict(value=1),*self.all[2:]])
        self.assertEqual((r["next_gate"],r["ignored"]),("transfer",1))
        self.assertEqual(r["facts"]["readback"],"yes")
