import itertools
import unittest
from model import budget, judge, fixture

class PaperLab(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]
        self.r=self.f["receipts"]
    def test_times(self):
        results=[judge(self.c,t,d,self.r) for t,d in self.f["snapshots"]]
        self.assertEqual([x["status"] for x in results],["within-window","within-window","stalled",
                         "within-window","idle-confirmed","duty-unknown"])
        self.assertEqual([x["age"] for x in results],[1,5,6,2,2,2])
        self.assertEqual([x["seq"] for x in results],[1,1,1,2,2,2])
        self.assertIn(7,self.f["beats"])

    def test_one_card_independent_placement(self):
        universe=range(-1,5)
        for effective,arrival in itertools.product(universe,repeat=2):
            card=self.r[0]|dict(when=effective,seen=arrival)
            eligible={(a,b) for b in range(5) for a in range(b+1)}
            for query in range(5):
                valid=(effective,arrival) in eligible and arrival<=query
                x=judge(self.c,query,"work",[card])
                self.assertEqual(x["when"],effective if valid else 0)
                self.assertEqual(x["seq"],int(valid))

    def test_budget_independent_schedule(self):
        for g,e,p,r,h in itertools.product(range(3),range(3),range(3),range(3),range(12)):
            ranges=budget(dict(normal=g,notice=e,poll=p,restore=r,horizon=h))
            accepted=[]
            healthy=[a+b for a,b in itertools.product(range(g+1),range(e+1))]
            for threshold in range(13):
                possible_restores=[threshold+1+a+b for a,b in itertools.product(range(p+1),range(r+1))]
                if all(x<=threshold for x in healthy) and all(x<=h for x in possible_restores):
                    accepted.append(threshold)
            self.assertEqual(ranges["feasible"],accepted)

    def test_later_redelivery_does_not_refresh(self):
        card=self.r[0]|dict(seen=7)
        self.assertEqual(judge(self.c,7,"work",[self.r[0],card])["age"],6)
        self.assertEqual(judge(self.c,7,"work",[self.r[0],card])["rejected"],1)

    def test_wrong_receipts_do_not_refresh(self):
        invalid=[{"stream":"other"},{"clock":"other"},{"epoch":"other"},{"ok":False},{"ok":None},
                 {"seq":True},{"when":True},{"when":0},{"when":7,"seen":6}]
        for change in invalid:
            card=(self.r[0]|dict(seq=2,when=4,seen=5))|change
            got=judge(self.c,7,"work",[self.r[0],card])
            self.assertEqual((got["seq"],got["when"],got["rejected"]),(1,1,1))

    def test_no_budget_and_busy_indeterminate(self):
        self.assertEqual(budget(self.f["budget"]),dict(lo=5,hi=6,feasible=[5,6]))
        self.assertEqual(budget(self.f["budget"]|dict(horizon=10))["feasible"],[])
        self.assertEqual(judge(self.c,100,None,[])["status"],"duty-unknown")
        self.assertEqual(judge(self.c,100,"idle",[])["status"],"idle-confirmed")
        self.assertEqual(judge(self.c,100,"work",[])["status"],"stalled")
