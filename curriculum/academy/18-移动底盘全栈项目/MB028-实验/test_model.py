import itertools
import unittest
from fractions import Fraction as Q
from model import choose,fixed_count,period

class ModelTests(unittest.TestCase):
    def test_known(self):
        self.assertEqual(('period',('eligible',(0,1)),('eligible',(Q(10,41),Q(10,39)))),choose((0,1,True),(4,'1/10',1,2,True),None,0))
        self.assertEqual('fixed',choose((4,1,True),('1/4','1/10',0,2,True),None,0)[0])
        self.assertEqual('fixed',choose((2,1,True),('1/2','1/5',1,2,True),'fixed','1/5')[0])
        self.assertEqual('period',choose((2,1,True),('1/2','1/5',1,2,True),'fixed',0)[0])
        self.assertEqual('period',choose((0,1,True),(1,0,2,2,True),None,0)[0])
        self.assertEqual('fixed',choose((0,1,True),(4,'1/10',3,2,True),'period',0)[0])
    def test_independent_gate_events(self):
        n=0
        for f,w,a in itertools.product([Q(i,4) for i in range(1,17)], (1,2,3,5),[Q(i,10) for i in range(10)]):
            p=1/f
            observed=sum(a*p < phase*p <= a*p+w for phase in range(32))
            l,u=fixed_count((observed,w,True))[1]
            self.assertLessEqual(l,f)
            self.assertLessEqual(f,u)
            self.assertLess(abs(Q(observed)-f*w),1)
            n+=1
        self.assertEqual(640,n)
    def test_independent_reciprocal(self):
        n=0
        for tick,err,age in itertools.product(range(1,9),(Q(0),Q(1,4),Q(1,2)),range(4)):
            status,ip=period((tick,err,age,2,True))
            if age>2:
                self.assertEqual(('stale',None),(status,ip))
            else:
                periods={Q(j,4) for j in range(1,40) if abs(Q(j,4)-tick)<=err}
                rates={1/p for p in periods}
                self.assertEqual(('eligible',(min(rates),max(rates))),(status,ip))
            n+=1
        self.assertEqual(96,n)
    def test_gates_and_equality(self):
        self.assertEqual('conflict',choose((1,1,True),('1/4','1/100',0,2,True),None,0)[0])
        self.assertEqual('incomparable_support',choose((0,1,True),(4,0,0,0,True),None,0,False)[0])
        self.assertEqual('no_estimator',choose((1,1,False),(1,1,0,2,True),None,0)[0])
        self.assertEqual('fixed',choose((2,1,True),('1/2','1/5',1,2,True),'fixed','2/21')[0])
