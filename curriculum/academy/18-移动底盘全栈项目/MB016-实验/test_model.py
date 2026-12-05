import itertools
import unittest
from fractions import Fraction as Q
from model import inspect

class TestModel(unittest.TestCase):
    def test_cases(self):
        cases=(
            ((1,0),(0,3,3,2)),
            ((0,1),(3,0,0,-1)),
            ((-1,0),(0,-3,-3,-4)),
            ((0,-1),(-3,0,0,-1)),
            ((Q(3,5),Q(4,5)),(Q(12,5),Q(9,5),Q(9,5),Q(4,5))),
        )
        for e,a in cases:
            self.assertEqual(('instantaneous_constraint',a),inspect((3,0),e,1,1))
    def test_independent_construct(self):
        # Build a contact velocity along the heading, plus a chosen motion of
        # the offset vector from contact to swivel. Invert the 90-degree
        # displacement mapping to create corresponding body pivot coordinates.
        headings=((1,0),(0,1),(-1,0),(0,-1),(Q(3,5),Q(4,5)),(Q(-4,5),Q(3,5)))
        count=0
        for (ex,ey),d,w,u,rate in itertools.product(headings,(1,2,3),(-2,-1,1,2),range(-2,3),range(-2,3)):
            vpx=u*ex-d*rate*ey
            vpy=u*ey+d*rate*ex
            p=(Q(vpy,w),Q(-vpx,w))
            self.assertEqual(('instantaneous_constraint',(u,d*rate,rate,rate-w)),inspect(p,(ex,ey),d,w))
            count+=1
        self.assertEqual(1800,count)
    def test_no_solution_is_not_zero(self):
        self.assertEqual(('zero_trail_undetermined',None),inspect((3,0),(0,1),0,1))
        self.assertEqual(('zero_trail_incompatible',None),inspect((3,0),(1,0),0,1))
        self.assertEqual(('uncovered',None),inspect((3,0),None,1,1))
        self.assertEqual(('uncovered',None),inspect((3,0),(1,0),1,1,False))
        self.assertEqual(('invalid',None),inspect((3,0),(1,1),1,1))
        self.assertEqual(('invalid',None),inspect((3,0),(1,0),-1,1))
    def test_symmetries(self):
        p=(3,-2); e=(Q(3,5),Q(4,5))
        for w in range(-3,4):
            status,n=inspect(p,e,2,w)
            self.assertEqual((status,tuple(-x for x in n)),inspect(p,e,2,-w))
            self.assertEqual((status,n),inspect((-p[1],p[0]),(-e[1],e[0]),2,w))
