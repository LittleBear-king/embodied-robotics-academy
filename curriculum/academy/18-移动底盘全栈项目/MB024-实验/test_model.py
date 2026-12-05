import itertools
import unittest
from fractions import Fraction as Q
from model import loadline

class Tests(unittest.TestCase):
    def test_known(self):
        self.assertEqual(('paper_load_covered',(4,2,10,5,5,8,4,True)),loadline(2,2,Q(1,2),1,12,2,4,3))
        self.assertEqual(('paper_load_exceeds',(16,8,10,11,-1,2,2,False)),loadline(8,2,Q(1,2),1,12,2,4,3))
        self.assertEqual(('only_zero_at_voltage',(20,10,10,10,0,0,0,True)),loadline(10,2,Q(1,2),1,12,2,4,0))
        self.assertEqual(('outside_positive_branch',(22,11,10,11,-1,None,None,False)),loadline(11,2,Q(1,2),1,12,2,4,0))
    def test_independent_grid(self):
        # Start from counter-voltage and candidate current grid; keep
        # candidates only when their forward voltage consumption is affordable.
        n=0
        for e,u,r,cap,demand in itertools.product(range(8),range(5),range(1,4),(0,1,Q(5,2),4),(0,1,3,4)):
            lattice=[Q(k,6) for k in range(25) if e+r*Q(k,6)<=u]
            usable=[i for i in lattice if i<=cap]
            state,row=loadline(e,2,Q(1,2),r,u+2,2,cap,demand)
            if not lattice:
                self.assertEqual(('outside_positive_branch',None,None,False),(state,*row[-3:]))
            else:
                allowed=demand in usable
                want='only_zero_at_voltage' if max(lattice)==0 else 'paper_load_covered' if allowed else 'paper_load_exceeds'
                self.assertEqual((want,max(lattice),max(usable),allowed),(state,*row[-3:]))
            n+=1
        self.assertEqual(1920,n)
    def test_gates(self):
        self.assertEqual(('uncovered',None),loadline(8,2,Q(1,2),1,12,None,4,3))
        self.assertEqual(('uncovered',None),loadline(8,2,Q(1,2),1,12,2,4,3,False))
        self.assertEqual(('invalid_contract',None),loadline(-1,2,Q(1,2),1,12,2,4,3))
        self.assertEqual(('invalid_contract',None),loadline(1,2,Q(1,2),0,12,2,4,3))
    def test_current_cap_differs_from_voltage(self):
        status,r=loadline(2,2,Q(1,2),1,12,2,2,3)
        self.assertEqual('paper_load_exceeds',status)
        self.assertGreater(r[4],0)
        self.assertEqual((8,2,False),r[-3:])
