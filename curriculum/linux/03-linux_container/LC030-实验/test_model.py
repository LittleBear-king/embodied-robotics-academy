from copy import deepcopy
import unittest
from model import cases,check,FIELDS

class Verify(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),15)
        for name,b,want in rows:
            with self.subTest(case=name):
                self.assertEqual(check(b),want)

    def test_baseline_against_endpoints(self):
        _,b,_=next(cases())
        p,q=b["points"][0],b["points"][-1]
        self.assertEqual(check(b)["total"],[q[k]-p[k] for k in (*FIELDS,"t")])
        self.assertEqual(check(b)["task_head"],1)
        for group,occupancy,cap in ((0,11,12),(1,4,8)):
            self.assertEqual(b["rules"]["task_chain"][group],[cap,occupancy])
            self.assertLessEqual(occupancy+1,cap)
        self.assertGreater(11+2,12)

    def test_pressure_possible_worlds(self):
        # Ten equal time cells with three cells of pressure: same endpoints.
        a=[1,1,1,0,0,0,0,0,0,0]
        b=[1,0,0,0,0,1,0,0,1,0]
        self.assertEqual(sum(a),sum(b))
        self.assertGreaterEqual(sum(a[:5]),2)
        self.assertLess(sum(b[:5]),2)
        _,old,_=next(cases())
        new=deepcopy(old)
        new["rules"]["paper_pressure"]=[1000000,300000]
        self.assertEqual(check(new)["pressure"],["GUARANTEED",300000,300000])
