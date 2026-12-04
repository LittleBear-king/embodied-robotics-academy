from itertools import product
import unittest
from model import card,judge,fixture

class GateTest(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]
        self.good=[card(self.c,*x) for x in self.f["examples"]["two"]]

    def test_fixed(self):
        want={"service-only":"pending","peripheral-only":"pending","two":"eligible-to-recommend",
              "cache-old":"pending","failed":"readiness-failed"}
        for k,v in self.f["examples"].items():
            r=judge(self.c,15,[card(self.c,*x) for x in v])
            self.assertEqual(r["state"],want[k])
            self.assertFalse(r["confirm_written"] or r["actual_run"])

    def test_independent_time_grid(self):
        valid={(t,m) for m in range(10,20) for t in range(m,min(20,m+4))}
        pairmap={(x,y) for x in range(10,20) for y in range(max(10,x-2),min(20,x+3))}
        for a,b,t in product(range(9,22),repeat=3):
            got=judge(self.c,t,[card(self.c,"service",a,a,True),card(self.c,"peripheral",b,b,True)])
            expect=("outside-trial" if t<10 or t>=20 else
                    ("pending" if (t,a) not in valid or (t,b) not in valid else
                     ("eligible-to-recommend" if (a,b) in pairmap else "not-coherent")))
            self.assertEqual(got["state"],expect)

    def test_mismatched_proof(self):
        for wrong in (dict(ticket="t1"),dict(clock="other"),dict(image="paper-A"),dict(role="show"),
                      dict(source="app-check"),dict(seen=16),dict(seen=12),dict(okay=1)):
            r=judge(self.c,15,[self.good[0],self.good[1]|wrong])
            self.assertEqual((r["state"],r["ignored"]),("pending",1))

    def test_conflicting(self):
        r=judge(self.c,15,self.good+[self.good[1]|dict(okay=False)])
        self.assertEqual(r["state"],"conflicting")

    def test_freshness_and_end(self):
        self.assertEqual(judge(self.c,16,self.good)["state"],"eligible-to-recommend")
        self.assertEqual(judge(self.c,17,self.good)["state"],"pending")
        self.assertEqual(judge(self.c,20,self.good)["state"],"outside-trial")

    def test_independent_boolean_combinations(self):
        for a,b in product([True,False,None],repeat=2):
            xs=[card(self.c,k,13,14,v) for k,v in zip(("service","peripheral"),(a,b)) if v is not None]
            expected="readiness-failed" if False in (a,b) else ("pending" if None in (a,b) else "eligible-to-recommend")
            self.assertEqual(judge(self.c,15,xs)["state"],expected)
