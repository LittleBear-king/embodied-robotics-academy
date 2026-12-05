import itertools
import unittest
from fractions import Fraction as F
from model import calibrate

class Cases(unittest.TestCase):
    def test_hand(self):
        k=['toy','toy']
        self.assertEqual(('left_greater',((299,301),(287,289),(-14,-10),(F(287,301),F(289,299)))),calibrate((2990,3010,10,10),(2870,2890,10,10),k))
        self.assertEqual('equal_exact',calibrate((3000,3000,10,10),(3000,3000,10,10),k)[0])
        self.assertEqual('zero_possible',calibrate((2950,3050,10,10),(2930,2990,10,10),k)[0])
        self.assertEqual('zero_possible',calibrate((10,12,1,1),(12,12,1,1),k)[0])
    def test_reverse_independent(self):
        n=0
        records=list(itertools.product(range(4,7),range(3),range(1,4),range(2)))
        for l,r in itertools.product(records,repeat=2):
            def witness(card):
                d,w,t,b=card
                vals={F(x,y) for x,y in itertools.product(range(d,d+w+1),range(t,t+b+1))}
                return (d,d+w,t,t+b),vals
            a,u=witness(l)
            b,v=witness(r)
            diff={y-x for x,y in itertools.product(u,v)}
            ratio={y/x for x,y in itertools.product(u,v)}
            # The question is interval enclosure, not whether a discrete
            # integer-operation sample happens to contain an exact zero.
            label=('right_greater' if min(diff)>0 else 'left_greater' if max(diff)<0 else
                'equal_exact' if diff=={0} else 'zero_possible')
            self.assertEqual((label,tuple((min(s),max(s)) for s in (u,v,diff,ratio))),calibrate(a,b,('same','same')))
            n+=1
        self.assertEqual(2916,n)
    def test_gate(self):
        a,b=(10,12,2,2),(10,11,2,2)
        self.assertEqual(('scope_mismatch',None),calibrate(a,b,('base','loaded')))
        self.assertEqual(('uncovered',None),calibrate(a,b,('loaded','loaded'),False))
        self.assertEqual(('uncovered',None),calibrate(a,(None,11,2,2),('loaded','loaded')))
        self.assertEqual(('invalid_interval',None),calibrate(a,(10,11,0,2),('loaded','loaded')))
    def test_swap_and_scale(self):
        a,b=(2990,3010,9,11),(2870,2890,9,11)
        k=('same','same')
        _,(l,r,d,q)=calibrate(a,b,k)
        _,(l2,r2,d2,q2)=calibrate(b,a,k)
        self.assertEqual((r,l,(-d[1],-d[0]),(1/q[1],1/q[0])),(l2,r2,d2,q2))
        self.assertEqual(calibrate(a,b,k),calibrate(tuple(x*3 for x in a),tuple(x*3 for x in b),k))
