import itertools
import unittest
from fractions import Fraction as Q
from model import piece,summarize

class ModelTests(unittest.TestCase):
    def test_fixed_and_gaps(self):
        rows=((2,1,1,3,'sustained'),(4,2,0,-2,'transient'),(1,0,0,5,'unknown'))
        self.assertEqual(('paper_balance',((6,8,-2,(4,2,1)),((3,4,1),0))),summarize(rows,(3,4,1)))
        self.assertEqual(('destinations_uncovered',((6,8,-2,(4,2,1)),None)),summarize(rows))
        self.assertEqual('destination_gap',summarize(rows,(1,2,3))[0])
        self.assertEqual('destination_excess',summarize(rows,(3,4,2))[0])
        self.assertEqual((4,4),piece(4,2,-2,-2))
    def test_constructed_work(self):
        # Construct sign-stable halves using a center zero at a known time.
        # Find exact work by virtual angle integration separately, no search
        # for zero crossing or power-triangle ratios from whole endpoints.
        n=0
        for side,l,r,k,tau in itertools.product((-1,1),range(1,5),range(1,5),range(1,4),(-3,-1,0,1,2)):
            w0=side*k*l
            w1=-side*k*r
            signed=(Q(tau*w0*l,2),Q(tau*w1*r,2))
            expect=(sum(max(0,x) for x in signed),sum(max(0,-x) for x in signed))
            self.assertEqual(expect,piece(l+r,w0,w1,tau))
            n+=1
        self.assertEqual(480,n)
    def test_sign_and_refinement(self):
        for t,a,b,torque in itertools.product(range(1,4),range(-2,3),range(-2,3),range(-2,3)):
            p=piece(t,a,b,torque)
            self.assertEqual(p,piece(t,-a,-b,-torque))
            mid=Q(a+b,2)
            x,y=piece(Q(t,2),a,mid,torque),piece(Q(t,2),mid,b,torque)
            self.assertEqual(p,tuple(i+j for i,j in zip(x,y)))
    def test_missing_and_time(self):
        self.assertEqual(('uncovered',None),summarize(((1,None,1,1,'unknown'),)))
        self.assertEqual(('uncovered',None),summarize(((1,1,1,1,'unknown'),),None,False))
        self.assertEqual(('invalid_ledger',None),summarize(((0,1,1,1,'unknown'),)))
        self.assertEqual('invalid_destinations',summarize(((1,1,1,-1,'unknown'),),(-1,1,1))[0])
