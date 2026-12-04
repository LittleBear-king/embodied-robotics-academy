from itertools import product
import unittest
from model import report,analyze,first_poll,budget

class LatencyTests(unittest.TestCase):
    def test_table(self):
        b=report()["base"]
        self.assertEqual(b["total"],(19,22))
        self.assertEqual(b["stages"],[(1,3),(1,4),(2,6),(5,10),(2,7)])
        self.assertEqual(b["dominant"],[])
        self.assertEqual(report()["strong"]["dominant"],[3])
    def test_reject_and_partial(self):
        rr=report()
        self.assertEqual(rr["missing"]["total"],(19,22))
        self.assertEqual(rr["missing"]["stages"][1:3],[None,None])
        self.assertEqual(rr["missing"]["status"],"partial")
        for k in ("contradiction","wrong_clock","wrong_event"):
            self.assertEqual(rr[k],{"status":"reject"})
    def test_budget(self):
        self.assertEqual([budget((5,10),q) for q in (4,5,7,10)],
                         ["fail","unknown","unknown","pass"])
        self.assertEqual(budget(None,0),"unknown")
    def test_polytope_oracle(self):
        opts=[(x,y) for x in range(4) for y in range(x,4)]
        count=0
        for windows in product(opts,repeat=3):
            count+=1
            rows=[dict(clock="A",event="E",window=w) for w in windows]
            triples=[(a,b,c) for a,b,c in product(*(range(x,y+1) for x,y in windows)) if a<=b<=c]
            outcome=analyze(rows,"A","E")
            if not triples:
                self.assertEqual(outcome,{"status":"reject"})
                continue
            bounds=[]
            for i,j in [(0,1),(1,2),(0,2)]:
                values=[t[j]-t[i] for t in triples]
                bounds.append((min(values),max(values)))
            self.assertEqual(outcome["stages"],bounds[:2])
            self.assertEqual(outcome["total"],bounds[-1])
        self.assertEqual(count,1000)
    def test_poll_oracle(self):
        for start,p,event,d in product(range(-2,5),range(1,8),range(-3,13),(None,1,3,6)):
            end=None if d is None else event+d
            brute=next((x for x in range(start,27,p) if x>=event and (end is None or x<end)),None)
            self.assertEqual(first_poll(start,p,event,end),brute)
    def test_poll_boundary(self):
        self.assertEqual(first_poll(0,10,23),30)
        self.assertEqual(first_poll(0,10,20),20)
        self.assertIsNone(first_poll(0,10,11,20))
        self.assertEqual(first_poll(0,10,11,21),20)
        self.assertEqual(first_poll(30,10,2),30)
        with self.assertRaises(ValueError):
            first_poll(0,0,0)
