import unittest
from itertools import product
from model import fixture, replay

class TestFairness(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        self.assertEqual(replay(**f,rotate=False), {"trace":[0]*8,"waits":[[0]*8,[],[]],
                         "pending_age":[[],[8,5],[8,4]]})
        self.assertEqual(replay(**f,rotate=True), {"trace":[0,1,2,0,1,2,0,0],
                         "waits":[[0,2,4,4],[1,1],[2,1]],"pending_age":[[4,3,2,1],[],[]]})
        with self.assertRaises(ValueError):
            replay([0],[[True]],1,True)
        with self.assertRaises(ValueError):
            replay([0,0],[[1]],1,False)

    def test_exhaustive(self):
        for flat in product(range(2),repeat=12):
            rows=[list(flat[i:i+3]) for i in range(0,12,3)]
            for rotate in (False,True):
                counts=[0,0,0]
                order=[0,1,2]
                trace=[]
                for row in rows:
                    counts=[a+b for a,b in zip(counts,row)]
                    chosen=next((i for i in order if counts[i]),None)
                    trace.append(chosen)
                    if chosen is not None:
                        counts[chosen]-=1
                        if rotate:
                            j=order.index(chosen)+1
                            order=order[j:]+order[:j]
                got=replay([0,0,0],rows,4,rotate)
                self.assertEqual(got["trace"],trace)
                self.assertEqual([len(p) for p in got["pending_age"]],counts)
                for i in range(3):
                    self.assertEqual(sum(r[i] for r in rows),len(got["waits"][i])+counts[i])
