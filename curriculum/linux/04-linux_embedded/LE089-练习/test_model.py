from itertools import product
import unittest
from model import audit,fixture,specimen

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.rs=[specimen(self.f,*x) for x in self.f["records"]]

    def test_history_not_now(self):
        a=audit(self.f,15,self.rs,True)
        b=audit(self.f,25,self.rs,True)
        self.assertEqual((a["matched"],b["matched"]),(["blue","red"],["blue"]))
        self.assertEqual((a["status"],b["status"]),("threshold-evidenced-paper","threshold-not-evidenced"))
        self.assertFalse(a["permits_real_action"] or b["permits_real_action"])

    def test_independent_incidence(self):
        domains={"red":set(range(10,20)),"blue":set(range(10,30)),"green":set(range(13,19))}
        for t,bits,n in product(range(9,32),product((0,1,2),repeat=3),range(1,5)):
            offered={k for k,z in zip(domains,bits) if z==2}
            eligible={k for k,ts in domains.items() if t in ts}
            matched=sorted(offered&eligible)
            rs=[specimen(self.f,k,z==2) for k,z in zip(domains,bits) if z!=0]
            r=audit(self.f|dict(threshold=n),t,rs,True)
            self.assertEqual(r["matched"],matched)
            self.assertEqual(r["status"]=="threshold-evidenced-paper",len(matched)>=n)

    def test_duplicates_never_distinct(self):
        r=audit(self.f,15,[self.rs[0]]*4,True)
        self.assertEqual((r["matched"],r["status"]),(["red"],"threshold-not-evidenced"))

    def test_scope(self):
        for key in ("target","scope","policy","object"):
            r=audit(self.f,15,[self.rs[0],self.rs[-1]|{key:"other"}],True)
            self.assertEqual((r["ignored"],r["matched"]),(1,["red"]))

    def test_conflicting_and_unknown(self):
        r=audit(self.f,15,self.rs+[self.rs[0]|dict(verified=False)],True)
        self.assertEqual(r["status"],"conflicting")
        self.assertEqual(audit(self.f,15,self.rs,False)["status"],"time-evidence-missing")

    def test_boundary(self):
        self.assertIn("red",audit(self.f,19,self.rs,True)["matched"])
        self.assertNotIn("red",audit(self.f,20,self.rs,True)["matched"])
        self.assertEqual(audit(self.f,30,self.rs,True)["matched"],[])
