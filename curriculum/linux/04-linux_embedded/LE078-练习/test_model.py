from itertools import product
import unittest
from model import cards,decide,fixture

class Validate(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]
        self.good=cards(self.c,self.f["examples"]["accept"])

    def test_reference(self):
        status={k:decide(self.c,15,cards(self.c,v))["status"] for k,v in self.f["examples"].items()}
        self.assertEqual(status,{"accept":"read-qualified","changed":"needs-rebuild","incomplete":"pending",
                                "callback-only":"pending","failed-state":"needs-rebuild"})

    def test_independent_grid(self):
        keys=("identity","config","state","sample")
        for values in product([True,False,None],repeat=4):
            n=values[:3].count(False)
            want=("needs-rebuild" if n else ("read-rejected" if values[-1] is False
                   else ("read-qualified" if values.count(True)==4 else "pending")))
            self.assertEqual(decide(self.c,15,cards(self.c,dict(zip(keys,values))))["status"],want)

    def test_independent_clock_grid(self):
        legal={(q,a,b) for a in range(10,20) for q in range(a,min(20,a+4))
               for b in range(a,q+1)}
        for q,m,s in product(range(9,22),repeat=3):
            result=decide(self.c,q,[self.good[-1]|dict(made=m,seen=s)])
            self.assertEqual(result["proof"].get("sample")=="yes",(q,m,s) in legal)

    def test_conflict_quality_and_old_sample(self):
        extra=self.good[0]|dict(value=False)
        self.assertEqual(decide(self.c,15,[*self.good,extra])["status"],"conflicting")
        self.assertEqual(decide(self.c,15,[*self.good[:-1],self.good[-1]|dict(value=False)])["status"],"read-rejected")
        self.assertEqual(decide(self.c,15,[*self.good[:-1],self.good[-1]|dict(made=9)])["status"],"pending")

    def test_scope(self):
        for d in (dict(attempt="wake-A"),dict(role="diag"),dict(clock="other"),dict(value=1),dict(seen=True)):
            r=decide(self.c,15,[self.good[0]|d,*self.good[1:]])
            self.assertEqual((r["status"],r["ignored"]),("pending",1))

    def test_end_and_freshness(self):
        self.assertEqual(decide(self.c,16,self.good)["status"],"read-qualified")
        self.assertEqual(decide(self.c,17,self.good)["status"],"pending")
        self.assertEqual(decide(self.c,20,self.good)["status"],"outside-window")
