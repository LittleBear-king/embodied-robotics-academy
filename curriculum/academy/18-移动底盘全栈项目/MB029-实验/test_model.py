import itertools
import unittest
from fractions import Fraction as Q
from model import run

class Tests(unittest.TestCase):
    def test_closed_form(self):
        n=0
        for a,b,k,s,r,x in itertools.product((Q(0),Q(1,4),Q(3,4),Q(1)),(Q(-1,2),Q(0),Q(1,2)),(Q(0),Q(1,2),Q(1),Q(3)),(-1,1),(-1,0,1),(0,1)):
            _,(sign,l,mag,log)=run(a,b,k,s,1,r,x,5)
            lam=a-b*k*s
            self.assertEqual(lam,l)
            f=b*k*r
            states=[x+q*f if lam==1 else f/(1-lam)+(x-f/(1-lam))*lam**q for q in range(6)]
            self.assertEqual(states[:-1],[l[0] for l in log])
            self.assertEqual(states[1:],[l[-1] for l in log])
            self.assertEqual([s*j for j in states[:-1]],[l[1] for l in log])
            self.assertEqual([k*(r-s*j) for j in states[:-1]],[l[4] for l in log])
            n+=1
        self.assertEqual(576,n)
    def test_hand(self):
        a=run(Q(3,4),Q(1,2),Q(3,4),1,1,1,0,3)[1]
        b=run(Q(3,4),Q(1,2),Q(3,4),-1,1,1,0,3)[1]
        self.assertEqual(('counteracting',Q(3,8),'shrinks'),a[:3])
        self.assertEqual(('reinforcing',Q(9,8),'grows'),b[:3])
        self.assertEqual([Q(3,8),Q(33,64),Q(291,512)],[r[-1] for r in a[3]])
        self.assertEqual([Q(3,8),Q(51,64),Q(651,512)],[r[-1] for r in b[3]])
    def test_display_and_reference(self):
        a=run(Q(3,4),Q(1,2),Q(3,4),1,1,1,0,4)[1]
        b=run(Q(3,4),Q(1,2),Q(3,4),1,-1,1,0,4)[1]
        self.assertEqual(a[:3],b[:3])
        for x,y in zip(a[-1],b[-1]):
            self.assertEqual(x[:2]+x[3:],y[:2]+y[3:])
            self.assertEqual(x[2],-y[2])
        c=run(Q(3,4),Q(1,2),Q(3,4),1,1,-1,0,4)[1]
        self.assertEqual(a[:3],c[:3])
        self.assertEqual([tuple(-v for v in row) for row in a[-1]],list(c[-1]))
    def test_gates(self):
        self.assertEqual(('uncovered',None),run(1,1,1,None,1,1,0,2))
        self.assertEqual(('uncovered',None),run(1,1,1,1,1,1,0,2,False))
        self.assertEqual(('invalid_contract',None),run(1,1,1,0,1,1,0,2))
        _,(sign,l,m,log)=run(Q(3,4),Q(1,2),Q(1,2),-1,1,1,0,3)
        self.assertEqual(('reinforcing',1,'neutral_magnitude'),(sign,l,m))
        self.assertEqual([Q(1,4),Q(1,2),Q(3,4)],[v[-1] for v in log])
