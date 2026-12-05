import itertools
import unittest
from fractions import Fraction as Q
from model import convert

class Tests(unittest.TestCase):
    def test_examples(self):
        x=(Q(3),-1,(10,0),(Q(-10,3),0),(Q(-20,3),1),(Q(-2,3),1))
        self.assertEqual(('synthetic_conversion',x),convert(600,'rpm','motor',((12,36,-1),),Q(1,10)))
        self.assertEqual(('synthetic_conversion',x),convert(-200,'rpm','wheel',((12,36,-1),),Q(1,10)))
        self.assertEqual(('synthetic_conversion',(3,-1,(3,-1),(-1,-1),(-2,0),(Q(-1,5),0))),convert(6,'rad_s','motor',((12,36,-1),),Q(1,10)))
        self.assertEqual(('synthetic_conversion',x),convert(20,'pi_rad_s','motor',((12,36,-1),),Q(1,10)))
    def test_independent_flux(self):
        n=0
        # Choose integer shaft rotations satisfying paired tooth advances first:
        # a*n0=s1*b*n1, c*n1=s2*d*n2.
        for a,b,c,d,s1,s2,k,(at,u) in itertools.product(*([(2,3,5)]*4),(-1,1),(-1,1),(-2,-1,0,1),(('motor','rpm'),('wheel','rps'))):
            n1=a*d*k
            n0=s1*b*d*k
            n2=s2*a*c*k
            self.assertEqual(a*n0,s1*b*n1)
            self.assertEqual(c*n1,s2*d*n2)
            src=60*n0 if at=='motor' else n2
            valid,(_,_,m,w,omega,v)=convert(src,u,at,((a,b,s1),(c,d,s2)),Q(1,4))
            self.assertEqual('synthetic_conversion',valid)
            self.assertEqual(((n0,0),(n2,0),(2*n2,1),(Q(n2,2),1)),(m,w,omega,v))
            n+=1
        self.assertEqual(2592,n)
    def test_gates(self):
        self.assertEqual(('uncovered',None),convert(600,'rpm',None,((1,2,-1),),1))
        self.assertEqual(('uncovered',None),convert(600,'rpm','motor',((1,2,None),),1))
        self.assertEqual(('invalid_contract',None),convert(600,'rpm','motor',((1,2,0),),1))
        self.assertEqual(('invalid_contract',None),convert(600,'rpm','motor',((1,2,-1),),0))
    def test_ground_basis(self):
        stage=((2,5,-1),(3,2,-1))
        a=convert(120,'rpm','motor',stage,Q(1,2),1)[1]
        b=convert(120,'rpm','motor',stage,Q(1,2),-1)[1]
        self.assertEqual(a[:-1],b[:-1])
        self.assertEqual((-a[-1][0],a[-1][1]),b[-1])
