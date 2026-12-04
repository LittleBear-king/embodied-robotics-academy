"""Synthetic sample-grid comparison. No time, device, or interface access."""
from fractions import Fraction as F
from itertools import product
from math import exp
import unittest


def tracks(x, steps):
    if type(x) not in (int,F) or x <= 0 or type(steps) is not int or not 0 <= steps <= 2048:
        raise ValueError("strict positive normalized step and finite count")
    exact = [1.]
    euler = [F(1)]
    factor = exp(-float(x))
    for _ in range(steps):
        exact.append(exact[-1]*factor)
        euler.append(euler[-1]*(1-x))
    return exact,euler


def regime(x):
    if type(x) not in (int,F) or x<=0:
        raise ValueError("normalized step")
    if x<=1:
        return "one-sided"
    if x<2:
        return "alternating-decay"
    if x==2:
        return "alternating-undamped"
    return "diverging"


class Lab(unittest.TestCase):
    def test_fixed(self):
        for step,expected,label in [
            (F(1,2),[1,F(1,2),F(1,4)],"one-sided"),
            (1,[1,0,0],"one-sided"),
            (F(3,2),[1,-F(1,2),F(1,4)],"alternating-decay"),
            (2,[1,-1,1],"alternating-undamped"),
            (3,[1,-2,4],"diverging")]:
            exact,euler=tracks(step,2)
            self.assertEqual(euler,expected)
            self.assertEqual(regime(step),label)
            self.assertAlmostEqual(exact[-1],exp(-2*float(step)))
        for args in ((0,4),(-1,4),(True,4),(0.5,4),(1,-1),(1,True),(1,2049)):
            with self.assertRaises(ValueError):
                tracks(*args)

    def test_independent_binomial(self):
        from math import comb
        checked=0
        for p,q,n in product(range(1,13),range(1,9),range(13)):
            x=F(p,q)
            a,b=tracks(x,n)
            expected=sum(F(comb(n,k))*(-x)**k for k in range(n+1))
            self.assertEqual(b[-1],expected)
            self.assertAlmostEqual(a[-1],exp(-float(n*x)),places=12)
            checked+=1
        self.assertEqual(checked,1248)

    def test_common_horizon_curve(self):
        for horizon in (F(1,2),1,2,4):
            prev=None
            for n in (16,32,64,128,256):
                exact,euler=tracks(F(horizon,n),n)
                err=exact[-1]-float(euler[-1])
                self.assertGreater(err,0)
                if prev is not None:
                    self.assertLess(err,prev)
                prev=err


if __name__ == "__main__":
    unittest.main()
