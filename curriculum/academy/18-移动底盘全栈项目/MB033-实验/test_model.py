import unittest
from math import pi,cos,sin,hypot,isfinite
from itertools import product
from model import step, compare

class Tests(unittest.TestCase):
    def check(self,p,q,eps=1e-11):
        for a,b in zip(p,q):
            self.assertAlmostEqual(a,b,delta=eps)

    def test_center_oracle(self):
        for v,w,d,theta in product((-2.,0.,1.),(-2.,-.2,.4,3.),(.25,.5,2.),(-2.,0.,1.)):
            x,y=(3.,-2.)
            R=v/w
            C=(x-R*sin(theta),y+R*cos(theta))
            a=w*d
            rx,ry=x-C[0],y-C[1]
            expected=(C[0]+rx*cos(a)-ry*sin(a),C[1]+rx*sin(a)+ry*cos(a),theta+a)
            self.check(step((x,y,theta),v,w,d,'arc'),expected)

    def test_domains(self):
        for kind in ('half','arc'):
            self.check(step((3.,4.,0.),2.,0.,.5,kind),(4.,4.,0.))
            self.check(step((3.,4.,0.),0.,2.,.5,kind),(3.,4.,1.))
            self.check(step((3.,4.,1.),99.,-1.,0.,kind),(3.,4.,1.))
            self.check(step((3.,4.,0.),2.,1e-30,1.,kind),(5.,4.,1e-30))
        for t in (-1,float('nan')):
            with self.assertRaises(ValueError): step((0,0,0),1,2,t,'arc')

    def test_errors(self):
        rows=[compare(n) for n in (1,2,4,8,16,32,64)]
        self.assertAlmostEqual(rows[0][1],1-2*2**.5/pi,delta=1e-14)
        for n,p,q in rows:
            self.assertLess(q,1e-13)
            self.assertGreater(p,0)
        for (_,p,_),(_,next_p,_) in zip(rows,rows[1:]):
            self.assertTrue(3.9 < p/next_p < 4.4)
        self.assertAlmostEqual(rows[-1][1]*64**2, (2*2**.5/pi)*pi**2/96,delta=1e-5)

    def test_equal_totals_not_equal_endpoints(self):
        for kind in ('half','arc'):
            a=(0.,0.,0.)
            b=step(step(a,0.,pi/2,1.,kind),1.,0.,1.,kind)
            c=step(step(a,1.,0.,1.,kind),0.,pi/2,1.,kind)
            self.check(b,(0.,1.,pi/2))
            self.check(c,(1.,0.,pi/2))
            self.assertAlmostEqual(hypot(b[0]-c[0],b[1]-c[1]),2**.5)

    def test_full_period_cancellation(self):
        for n in (2,4,8,16):
            _,p,q=compare(n,T=4.)
            self.assertLess(p,1e-13)
            self.assertLess(q,1e-13)
        expected=(0.,0.,2*pi)
        result=step((0.,0.,0.),1.,2*pi,1.,'half')
        self.assertAlmostEqual(hypot(result[0],result[1]),1.)
        self.check(step((0.,0.,0.),1.,2*pi,1.,'arc'),expected)
