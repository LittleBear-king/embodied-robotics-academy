from itertools import product
import unittest
from model import LOWER,cases,run

class Tests(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),9)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_replacement_reservation(self):
        for old,new,cap in product(range(9),range(9),range(5)):
            a,b=[sum(1 for _ in range(0,n,4)) for n in (old,new)]
            rows=run({"budget":[cap,2],"events":[("write","card",old),("write","card",new)]})
            if a<=cap:
                self.assertEqual(rows[1][0],"STORED" if a+b<=cap else "UNITS")
                self.assertEqual(rows[1][1],b if a+b<=cap else a)
        self.assertEqual(LOWER,{"card":8,"guide":4})

    def test_local_discard_is_not_hide(self):
        rows=run({"budget":[2,2],"events":[("hide","card",None),("discard","card",None)]})
        self.assertEqual(rows[0][5:],["HIDE",None])
        self.assertEqual(rows[1][5:],["L",8])
