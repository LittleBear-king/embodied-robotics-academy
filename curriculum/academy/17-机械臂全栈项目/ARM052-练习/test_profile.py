from fractions import Fraction as Q
from itertools import combinations, product
import unittest
from profile_model import profile

def lines(T,a,v):
    return ((a,Q(0)),(Q(0),v),(-a,a*T))

def points(T,a,v,x):
    intersections = {Q(0),x}
    for (m,n),(p,q) in combinations(lines(T,a,v),2):
        if m != p:
            u = (q-n)/(m-p)
            if 0 < u < x:
                intersections.add(u)
    return sorted(intersections)

def envelope_integral(T,a,v,x):
    coeffs=lines(T,a,v)
    grid=points(T,a,v,x)
    total=Q(0)
    for lo,hi in zip(grid,grid[1:]):
        mid=(lo+hi)/2
        m,b=min(coeffs,key=lambda pair: pair[0]*mid+pair[1])
        total+=m*(hi*hi-lo*lo)/2+b*(hi-lo)
    return total

class Review(unittest.TestCase):
    def test_hand_examples(self):
        short,bound,long=(profile(d,2,4) for d in (2,8,16))
        self.assertEqual((short.kind,bound.kind,long.kind),("triangle","boundary","trapezoid"))
        self.assertEqual((short.duration,bound.duration,long.duration),(2,4,6))
        self.assertEqual([long.state(t) for t in (0,2,4,6)],[(0,0),(4,4),(12,4),(16,0)])

    def test_independent_area_and_minimum(self):
        groups=("short","boundary",1,2,Q(1,2))
        checked=0
        for a,q,g in product((Q(1),Q(2),Q(3)),(Q(1),Q(2),Q(3),Q(1,2)),groups):
            v=a*q+(g=="short")
            d=a*q*q+(0 if isinstance(g,str) else v*g)
            run=profile(d,a,v)
            T=run.duration
            self.assertEqual(envelope_integral(T,a,v,T),d)
            self.assertLess(envelope_integral(T-Q(1,20),a,v,T-Q(1,20)),d)
            self.assertGreater(envelope_integral(T+Q(1,20),a,v,T+Q(1,20)),d)
            mesh=set(points(T,a,v,T))|{Q(i,9)*T for i in range(10)}
            for t in mesh:
                s,w=run.state(t)
                self.assertEqual(s,envelope_integral(T,a,v,t))
                self.assertEqual(w,min(m*t+b for m,b in lines(T,a,v)))
                self.assertTrue(0 <= s <= d and 0 <= w <= v)
            checked+=1
        self.assertEqual(checked,60)

    def test_single_segment_limits(self):
        p=profile(16,2,4)
        self.assertEqual(p.state(Q(1,2)),(Q(1,4),1))
        self.assertEqual(p.state(Q(11,2)),(Q(63,4),1))
        self.assertEqual(p.state(0)[1],p.state(p.duration)[1])
        self.assertEqual(p.state(2)[1],p.state(4)[1])

    def test_outside_teaching_domain(self):
        for bad in ((0,2,4),(-1,2,4),(1,0,4),(1,2,0),(True,2,4),(1.5,2,4),(3,2,4)):
            with self.assertRaises(ValueError):
                profile(*bad)
        p=profile(16,2,4)
        for t in (-1,7,True,0.5):
            with self.assertRaises(ValueError):
                p.state(t)

if __name__ == "__main__":
    unittest.main()
