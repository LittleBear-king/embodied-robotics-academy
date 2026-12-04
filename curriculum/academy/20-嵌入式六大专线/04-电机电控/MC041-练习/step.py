"""In-memory synthetic continuous scalar model; no device or external I/O."""
from math import exp, expm1, isfinite, log
from itertools import product
import unittest


def step(r,l,v,i0,t):
    values=r,l,v,i0,t
    if (any(type(x) not in (int,float) or not isfinite(x) or abs(x)>1e6 for x in values)
        or not 1e-6 <= r or not 1e-6 <= l or t<0):
        raise ValueError("bounded scalar model")
    steady=v/r
    weight=-expm1(-t*r/l)
    return i0+(steady-i0)*weight


class Lab(unittest.TestCase):
    def close(self,a,b):
        self.assertAlmostEqual(a,b,places=11)

    def test_gold_and_bad(self):
        self.close(step(2,4,6,0,0),0)
        self.close(step(2,4,6,0,2),3*(1-exp(-1)))
        self.close(step(2,4,6,4,2),3+exp(-1))
        self.close(step(2,4,6,-1,2*log(4/3)),0)
        self.close(step(2,4,-6,0,2),-3*(1-exp(-1)))
        self.close(step(2,4,6,3,9),3)
        self.assertGreater(step(1,1,1,0,1e-17),0)
        for args in [(0,1,1,0,1),(1,0,1,0,1),(1,1,1,0,-1),
                     (1,1,True,0,1),(1,1,1,0,float("nan")),
                     (1e-8,1,1,0,1),(1,1,1,0,1e7)]:
            with self.assertRaises(ValueError):
                step(*args)

    def test_independent_half_life(self):
        n=0
        for r,l,v,initial,k in product((1,2,4),(1,2,4),range(-3,4),range(-3,4),range(7)):
            end=v/r
            # Remaining deviation halves per time (L/R)*ln(2).
            expected=end+(initial-end)/(2**k)
            got=step(r,l,v,initial,k*log(2)*l/r)
            self.close(got,expected)
            self.assertLessEqual(min(initial,end),got)
            self.assertGreaterEqual(max(initial,end),got)
            n+=1
        self.assertEqual(n,3087)

    def test_segment_semigroup_and_symmetry(self):
        n=0
        for r,l,v,initial,a,b in product((1,4),(1,3),(-3,0,2),(-2,0,3),
                                       (0,0.125,1,6),(0,0.25,4)):
            total=step(r,l,v,initial,a+b)
            self.close(step(r,l,v,step(r,l,v,initial,a),b),total)
            self.close(step(r,l,-v,-initial,a+b),-total)
            n+=1
        self.assertEqual(n,432)


if __name__ == "__main__":
    unittest.main()
