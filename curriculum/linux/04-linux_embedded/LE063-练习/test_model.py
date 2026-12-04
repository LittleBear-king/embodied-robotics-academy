from itertools import product
import unittest
from model import compute,report,bytes_of,align

class SpaceTests(unittest.TestCase):
    def test_reference(self):
        d=report()
        self.assertEqual({k:v["status"] for k,v in d.items()},
                         dict(base="pass",overlap="fail",duplicate_copy="fail",interval="unknown",larger_slot="fail"))
        self.assertEqual(d["base"]["pools"]["slot"]["spare"],[2<<20,2<<20])
        self.assertEqual(d["base"]["pools"]["data"]["peak"],[90<<20,90<<20])
    def test_independent_overlap_and_dedup(self):
        options=[(a,b) for a in range(4) for b in range(a+1,5)]
        for first,second,duplicate in product(options,options,(True,False)):
            rows=[("x","A",*first,2,2),("x","A" if duplicate else "B",*second,2,2)]
            grid=[]
            for t in range(4):
                grid.append(len({name for name,s in zip(("A","A" if duplicate else "B"),(first,second))
                                 if t in range(*s)})*2)
            r=compute({"x":(10,0)},rows)
            self.assertEqual(r["pools"]["x"]["peak"],[max(grid),max(grid)])
    def test_intervals_with_missing_upper(self):
        for lo,hi,expected in [(8,12,"unknown"),(11,None,"fail"),(9,None,"unknown"),(10,10,"pass")]:
            r=compute({"x":(11,1)},[("x","a",0,1,lo,hi)])
            self.assertEqual(r["status"],expected)
    def test_conflicting_alias(self):
        self.assertEqual(compute({"x":(10,0)},[("x","a",0,1,2,2),("x","a",0,2,3,3)]),
                         {"status":"reject"})
    def test_unit_math(self):
        self.assertEqual((bytes_of(32,"MB"),bytes_of(32,"MiB")),(32000000,33554432))
        self.assertEqual(bytes_of("1.5","MiB"),1572864)
        self.assertEqual((align(4096,4096),align(4097,4096)),(4096,8192))
        with self.assertRaises(ValueError):
            bytes_of(1,"M")
    def test_no_pool_borrow(self):
        r=compute({"x":(10,0),"y":(90,0)},[("x","one",0,1,11,11)])
        self.assertEqual(r["status"],"fail")
        self.assertEqual(r["pools"]["y"]["spare"],[90,90])
