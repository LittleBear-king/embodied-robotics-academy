import itertools
import unittest
from fractions import Fraction as Q
from model import geometry

class TestGeometry(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(('corner_geometry_only',(Q(2,5),3,16,Q(16,9))),geometry(5,2))
        self.assertEqual(('corner_geometry_only',(Q(1,5),8,36,Q(9,16))),geometry(10,2))
        self.assertEqual(('corner_geometry_only',(Q(2,5),6,64,Q(16,9))),geometry(10,4))
        self.assertEqual(Q(2499),geometry(5,Q(49,10))[1][-1])
    def test_construct_forward(self):
        # Choose a rational circle point first, NOT by solving h(2r-h).
        # Its locus follows from the perpendicularity of angle in a semicircle,
        # represented here using normalized tangent-half-angle components.
        k=0
        for (m,n),r in itertools.product(((m,n) for n in range(2,18) for m in range(1,n)),(1,5,12)):
            t=Q(m,n)
            x=r*2*t/(1+t*t)
            y=r*(1-t*t)/(1+t*t)
            self.assertEqual(r*r,x*x+y*y)
            h=r-y
            state,row=geometry(r,h)
            self.assertEqual('corner_geometry_only',state)
            self.assertEqual((h/r,y,x*x,(x/y)**2),row)
            k+=1
        self.assertEqual(408,k)
    def test_boundaries(self):
        for r in range(1,41):
            for h,state in ((0,'flat_not_edge'),(r,'level_with_center_boundary'),(r+1,'face_before_corner'),(-1,'invalid')):
                self.assertEqual((state,None),geometry(r,h))
        self.assertEqual(('invalid',None),geometry(0,2))
        for i in range(4):
            flags=[True]*4
            flags[i]=None
            self.assertEqual(('uncovered',None),geometry(5,2,*flags))
            flags[i]=False
            self.assertEqual(('uncovered',None),geometry(5,2,*flags))
    def test_scale_monotonic(self):
        for r in range(2,20):
            ratios=[geometry(r,h)[1][-1] for h in range(1,r)]
            self.assertEqual(ratios,sorted(set(ratios)))
            for h in range(1,r):
                x=geometry(r,h)[1]
                y=geometry(r*3,h*3)[1]
                self.assertEqual((x[0],3*x[1],9*x[2],x[3]),y)
