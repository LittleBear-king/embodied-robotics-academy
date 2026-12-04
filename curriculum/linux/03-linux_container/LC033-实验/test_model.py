from itertools import product
import unittest
from model import cases,LOWER,replay

class Tests(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),8)
        for name,a,b in rows:
            with self.subTest(case=name):
                self.assertEqual(a,b)

    def test_independent_projection(self):
        for mode in (False,True):
            for kinds in product(("read","meta","update","intent"),repeat=4):
                events=[(k,"card",str(i)) for i,k in enumerate(kinds)]
                snapshots,tally=replay(events,mode)
                self.assertEqual(tally["copy_meta"],int(any(k!="read" for k in kinds)))
                self.assertEqual(tally["copy_data"],int(any(k in ("intent","update") or
                                                         k=="meta" and not mode for k in kinds)))
                self.assertEqual(snapshots[-1][2],next((v for k,_,v in reversed(events)
                                                       if k=="update"),"alpha"))
    def test_independent_paths_and_base(self):
        snapshots,tally=replay([("update","card","changed"),("read","guide",None)],True)
        self.assertEqual(snapshots[-1][2:6],["notes","n0","L","L"])
        self.assertEqual(LOWER,{"card":("alpha","m0"),"guide":("notes","n0")})
