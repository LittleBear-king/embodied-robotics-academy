from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest
from audit import ROSTER,FULL,PARTIAL,report,digest,LIMITS

class Audit(unittest.TestCase):
    def test_frozen_full_witness(self):
        groups,bounds,micro,k=report(ROSTER,FULL)
        self.assertEqual(groups,{'flat':(2,2),'rare':(-3,-3)})
        self.assertEqual(bounds,(F(-1,2),F(-1,2)))
        self.assertEqual(micro,F(1,3))
        self.assertEqual(k,6)
    def test_grid_weight_independent_formula(self):
        for a,b in product(range(7),repeat=2):
            if a+b:
                wanted=F(2*a-3*b,a+b)
                self.assertEqual(report(ROSTER,FULL,{'flat':a,'rare':b})[1],(wanted,wanted))
    def test_missing_bounds_via_completion(self):
        groups,bounds,micro,k=report(ROSTER,PARTIAL)
        self.assertEqual((groups['rare'],bounds,micro,k),((-7,0),(F(-5,2),1),None,5))
        vals=[]
        for v in range(LIMITS[0],LIMITS[1]+1):
            vals.append(report(ROSTER,tuple(replace(r,value=v) if r.value is None else r for r in PARTIAL))[1][0])
        self.assertEqual(bounds,(min(vals),max(vals)))
    def test_bad_manifest(self):
        mutations=[
            FULL[:-1], FULL+(FULL[0],),
            (replace(FULL[0],cluster='rare'),)+FULL[1:],
            (replace(FULL[0],spec='contract-v2/F1'),)+FULL[1:],
            (replace(FULL[0],value=9),)+FULL[1:],
        ]
        for rows in mutations:
            with self.assertRaises(ValueError):report(ROSTER,rows)
        with self.assertRaises(ValueError):report(ROSTER,FULL,{'flat':0,'rare':0})
    def test_order_invariance_and_semantic_change(self):
        self.assertEqual(report(ROSTER,FULL),report(ROSTER[::-1],FULL[::-1]))
        self.assertEqual(digest(ROSTER),digest(ROSTER[::-1]))
        self.assertNotEqual(digest(ROSTER),digest((replace(ROSTER[0],spec='different'),)+ROSTER[1:]))
    def test_whole_flat_cluster_replication_is_not_equal_rows(self):
        # New identifiers define a different roster but preserve the flat within-cluster mean.
        extra=tuple(replace(s,task=s.task+'copy',spec=s.spec+'copy') for s in ROSTER if s.cluster=='flat')
        ext=tuple(replace(r,task=r.task+'copy',spec=r.spec+'copy') for r in FULL if r.cluster=='flat')
        _,avg,micro,k=report(ROSTER+extra,FULL+ext)
        self.assertEqual(avg,(F(-1,2),F(-1,2)))
        self.assertEqual((micro,k),(1,10))
if __name__=='__main__':unittest.main()
