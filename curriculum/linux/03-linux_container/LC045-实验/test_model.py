import unittest
from itertools import product
from model import cases,replay

class Proof(unittest.TestCase):
    def test_fixtures(self):
        rows=list(cases())
        self.assertEqual(len(rows),9)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_deadline_and_receipt(self):
        for start,window in product(range(4),range(1,5)):
            for elapsed in range(window+2):
                due=start+elapsed
                events=[(start,"request","g1",window),(due,"deadline","g1",None),
                        (due,"cleanup","g1","verified")]
                got=replay(events)
                self.assertEqual(got[0][1][1],"EXPIRED" if elapsed>=window else "EARLY")
                self.assertIsNone(got[2])
                got=replay(events+[(due,"exit","g1",7),(due,"cleanup","g1","verified")])
                self.assertEqual(got[2],["g1",7,due])

    def test_relative_order_equal_tick(self):
        p=[(1,"request","g1",4)]
        x,y=(5,"exit","g1",0),(5,"deadline","g1",None)
        a,b=replay(p+[x,y]),replay(p+[y,x])
        self.assertEqual(a[1:],b[1:])
        self.assertNotEqual(a[0],b[0])
