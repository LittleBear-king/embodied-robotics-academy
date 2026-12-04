import unittest
from itertools import combinations_with_replacement, product
from model import fixture, phase, replay

class TestTime(unittest.TestCase):
    def test_fixed(self):
        x=fixture()
        self.assertEqual(replay(x["first"],x["period"],x["reads"]),
                         [(4,"would-block",None),(5,"count",1),(13,"count",2),
                          (13,"would-block",None),(14,"would-block",None),(21,"count",2)])
        self.assertEqual(phase(5,4,x["costs"],x["delays"]),([5,11,13,18,21],[5,12,18,24,31]))
        self.assertEqual(phase(2,2,[5,0,0],[0,0,0]),([2,7,7],[2,9,11]))
        with self.assertRaises(ValueError):
            replay(5,4,[13,5])
        with self.assertRaises(ValueError):
            replay(5,4,[True])
        with self.assertRaises(ValueError):
            replay(5,0,[5])

    def test_grid(self):
        for first,period in product(range(1,5),repeat=2):
            ticks=list(range(first,13,period))
            for reads in combinations_with_replacement(range(13),4):
                rest=ticks[:]
                want=[]
                for t in reads:
                    got=len([v for v in rest if v<=t])
                    rest=[v for v in rest if v>t]
                    want.append((t,"count",got) if got else (t,"would-block",None))
                self.assertEqual(replay(first,period,list(reads)),want)
