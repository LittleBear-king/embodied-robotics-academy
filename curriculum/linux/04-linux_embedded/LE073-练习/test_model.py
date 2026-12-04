import itertools
import unittest
from collections import Counter
from model import fixtures,partition

class TestWall(unittest.TestCase):
    def setUp(self):
        f=fixtures()
        self.c=f["context"]
        self.rows=f["A"]
        self.f=f

    def test_same_times_not_same_cause(self):
        a,b=(partition(self.c,self.f[key],self.c|dict(cpu=6)) for key in ("A","B"))
        self.assertEqual((a["wall"],b["wall"],a["cpu"],b["cpu"]),(20,20,[6,6],[6,6]))
        self.assertEqual(a["totals"],dict(queue=4,runnable=5,cpu=6,blocked=3))
        self.assertEqual(b["totals"],dict(queue=8,runnable=1,cpu=6,blocked=3))
        self.assertEqual((a["unknown"],b["unknown"]),(2,2))

    def test_independent_cell_oracle(self):
        c=self.c|dict(end=4)
        for cells in itertools.product(("queue","runnable","cpu","blocked",None),repeat=4):
            rows=[(x,i,i+1) for i,x in enumerate(cells) if x is not None]
            places=[(x,) if x is not None else ("runnable","cpu") for x in cells]
            worlds=[Counter(w) for w in itertools.product(*places)]
            for number in range(5):
                chosen=[w for w in worlds if w["cpu"]==number]
                result=partition(c,rows,c|dict(cpu=number))
                self.assertEqual(result["meter"],"meter-compatible" if chosen else "meter-total-conflict")
                expected=chosen or worlds
                self.assertEqual(result["cpu"],[min(w["cpu"] for w in expected),
                                               max(w["cpu"] for w in expected)])
                trial=partition(c,rows)
                self.assertEqual(result["runnable"][0],cells.count("runnable"))
                self.assertEqual(result["runnable"][1],max(w["runnable"] for w in expected))
                self.assertEqual(sum(trial["totals"].values())+trial["unknown"],trial["wall"])

    def test_scope(self):
        for change in (dict(clock="other"),dict(thread="a"),dict(request="x"),
                       dict(start=1),dict(end=19)):
            self.assertEqual(partition(self.c,self.rows,self.c|dict(cpu=7)|change)["meter"],
                             "meter-scope-conflict")

    def test_conflict_and_gap(self):
        a=partition(self.c,self.rows,self.c|dict(cpu=7))
        self.assertEqual((a["cpu"],a["unknown"],a["runnable"]),([7,7],2,[5,6]))
        self.assertEqual(partition(self.c,self.rows,self.c|dict(cpu=9))["cpu"],[6,8])

    def test_overlap_refused(self):
        for bad in (("cpu",18,21),("cpu",2,3),("cpu",18,18),("blocked",18,False),("other",18,19)):
            with self.assertRaises(ValueError):
                partition(self.c,self.rows+[bad])

    def test_reorder_does_not_change(self):
        self.assertEqual(partition(self.c,self.rows),partition(self.c,list(reversed(self.rows))))
