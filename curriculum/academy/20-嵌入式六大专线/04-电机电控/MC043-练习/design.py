"""Pure mathematical PI initialization. No real controller or I/O."""
from fractions import Fraction as F
from itertools import product
import unittest


def gains(r,l,w):
    if any(type(x) not in (int,F) or x<=0 for x in (r,l,w)):
        raise ValueError("positive exact parameters and angular rate")
    return F(l)*w,F(r)*w


def polynomials(r,l,kp,ki):
    return (kp,ki),(l,r+kp,ki)


def evaluate(coefficients,s):
    out=0
    for a in coefficients:
        out=out*s+a
    return out


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(gains(2,4,3),(12,6))
        self.assertEqual(polynomials(2,4,12,6),((12,6),(4,14,6)))
        self.assertEqual(polynomials(4,4,12,6),((12,6),(4,16,6)))
        self.assertEqual(evaluate((4,14,6),F(-1,2)),0)
        self.assertNotEqual(evaluate((4,16,6),F(-1,2)),0)
        self.assertEqual(F(evaluate((12,6),1),evaluate((4,14,6),1)),F(3,4))
        for args in ((0,1,1),(1,-1,1),(1,1,0),(1,1,False),(0.5,1,1)):
            with self.assertRaises(ValueError):
                gains(*args)

    def test_independent_factor_and_loop(self):
        n=0
        for r,l,w,s in product((1,2,3,5),(1,2,4),(F(1,2),1,3,7),(0,1,2,5)):
            kp,ki=gains(r,l,w)
            num,den=polynomials(r,l,kp,ki)
            # Independent scalar identity rather than copying coefficient formulas.
            self.assertEqual(evaluate(den,s), (l*s+r)*(s+w))
            self.assertEqual(evaluate(num,s), w*(l*s+r))
            self.assertEqual(F(evaluate(num,s),evaluate(den,s)),F(w,s+w))
            if s:
                p=F(1,l*s+r)
                c=kp+ki/s
                self.assertEqual((p*c)/(1+p*c), F(w,s+w))
            n+=1
        self.assertEqual(n,192)

    def test_unmatched_counterexamples(self):
        n=0
        for r,l,w in product((1,2,3),(1,2,3),(1,2,3)):
            kp,ki=gains(r,l,w)
            num,den=polynomials(r+1,l,kp,ki)
            self.assertLess(F(evaluate(num,1),evaluate(den,1)),F(w,1+w))
            self.assertEqual(F(evaluate(num,0),evaluate(den,0)),1)
            n+=1
        self.assertEqual(n,27)


if __name__ == "__main__":
    unittest.main()
