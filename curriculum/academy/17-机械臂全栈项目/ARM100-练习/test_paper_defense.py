from dataclasses import replace
from fractions import Fraction as Q
from itertools import combinations_with_replacement,product
import unittest
from paper_defense import EXPECTED,Context,Witness,classify,review,paper_transform
class Critique(unittest.TestCase):
    def test_named(self):
        self.assertEqual(review(),("unknown",None,"missing-or-unbound","unmeasured",False))
        for band,answer in (((1,2),("pass",(1,2))),
                            ((Q(9,4),Q(11,4)),("unknown",(Q(1,4),Q(3,4)))),
                            ((3,4),("fail",(-1,0)))):
            self.assertEqual(review(Witness(EXPECTED,band)),(*answer,"paper-only","unmeasured",False))
        self.assertEqual(review(Witness(EXPECTED,(Q(5,2),Q(5,2))))[:2],("pass",(Q(1,2),Q(1,2))))
    def test_wrong_or_hole(self):
        for key in ("fixture","revision","frame","units","epoch"):
            witness=Witness(replace(EXPECTED,**{key:"foreign"}),(1,2))
            self.assertEqual(review(witness),("unknown",None,"missing-or-unbound","unmeasured",False))
        self.assertEqual(review(Witness(EXPECTED,(1,2),"asserted-real"))[2],"missing-or-unbound")
        self.assertEqual(review(Witness(EXPECTED,(3,1)))[2],"invalid-paper-bounds")
        self.assertEqual(review(Witness(EXPECTED,(False,2)))[2],"invalid-paper-bounds")
        with self.assertRaises(ValueError): paper_transform((2,1),(10,20),0)
    def test_all_grid_worlds(self):
        levels=(0,1,2,Q(5,2),3,4)
        spans=tuple(combinations_with_replacement(levels,2))
        for h,o,d in product(spans,spans,(Q(1,4),Q(1,2),Q(1))):
            oh=lambda band:[Q(n,4) for n in range(17) if band[0]<=Q(n,4)<=band[1]]
            worlds=[x-y for x,y in product(oh(h),oh(o))]
            truths={v>=d for v in worlds}
            result={frozenset((False,)):"fail",frozenset((True,)):"pass",
                    frozenset((False,True)):"unknown"}[frozenset(truths)]
            self.assertEqual(classify(h,o,d),(result,(min(worlds),max(worlds))))
    def test_frame_object(self):
        basis={1:((0,1),(-1,0)),-1:((0,-1),(1,0))}
        for q,x,y,u,v in product((-1,1),range(-2,3),range(-2,3),range(-1,2),range(-1,2)):
            a,b=basis[q]
            self.assertEqual(paper_transform((x,y),(u,v),q),(u+x*a[0]+y*b[0],v+x*a[1]+y*b[1]))
        self.assertEqual(paper_transform((2,1),(10,20),1),(9,22))
        self.assertEqual(paper_transform((2,1),(10,20),-1),(11,18))
