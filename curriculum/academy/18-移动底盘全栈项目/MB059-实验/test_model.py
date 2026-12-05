from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import partial,repeated,source_check


class Verify(TestCase):
    def test_frozen(self):
        self.assertEqual(repeated(0,2,4,4,1),dict(mean=1,reported=2,actual_duplicate=2))
        self.assertEqual(repeated(0,2,4,4,2),dict(mean=F(4,3),reported=F(4,3),actual_duplicate=F(20,9)))
        self.assertEqual(partial(2,1,1,1,'1/2')['actual'],F(9,2))
        self.assertEqual(partial(2,1,1,-1,'1/2')['actual'],F(1,2))

    def test_repetition_iterative_worlds(self):
        for prior,noise,k in product((1,2,3),(1,2,3),range(7)):
            errors=[]
            for a,b in product((-1,1),repeat=2):
                m,p=F(a*prior),F(prior**2)
                z,r=F(b*noise),F(noise**2)
                for _ in range(k):
                    gain=p/(p+r)
                    m+=gain*(z-m)
                    p=(1-gain)*p
                errors.append(m*m)
            res=repeated(0,0,prior**2,noise**2,k)
            self.assertEqual(res['actual_duplicate'],sum(errors)/4)
            self.assertEqual(res['reported'],p)

    def test_shared_worlds(self):
        for c,a,b,sgn,w in product(range(3),range(3),range(3),(-1,1),(0,F(1,3),F(1,2),1)):
            errs=[(u*c+v*a,sgn*u*c+t*b)
                  for u,v,t in product((-1,1),repeat=3)]
            res=partial(c,a,b,sgn,w)
            self.assertEqual(res['cross'],F(sum(x*y for x,y in errs),8))
            self.assertEqual(res['actual'],F(sum((w*x+(1-w)*y)**2 for x,y in errs),8))

    def test_source_contract(self):
        a=dict(roots=['wheel0'],model='direct',value=3)
        self.assertEqual(source_check(a,a),'duplicate_in_classroom')
        self.assertEqual(source_check(a,dict(a,value=5)),'shared_need_joint_model')
        self.assertEqual(source_check(a,dict(a,roots=['wheel0','another'])),'shared_need_joint_model')
        self.assertEqual(source_check(a,dict(a,roots=['another'])),'disjoint_recorded_unknown_correlation')
        self.assertEqual(source_check(a,{}),'unknown')
