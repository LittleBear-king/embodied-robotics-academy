"""Exact offline regression and excitation; no adaptive device control."""
from fractions import Fraction as F
import math
import sys
import unittest

A=(1,0)
B=(0,1)
TRUE=(F(2),F(-1))
INIT=(F(0),F(5))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def gram(rows):
    return tuple(tuple(sum(p[i]*p[j] for p in rows) for j in range(2))
                 for i in range(2))


def min_eig(g):
    a,b=g[0]; _,c=g[1]
    return ((a+c)-math.hypot(a-c,2*b))/2


def adapt(rows,initial=INIT,mu=F(1,2)):
    est=initial
    for p in rows:
        residual=dot(p,TRUE)-dot(p,est)
        est=tuple(h+mu*f*residual for h,f in zip(est,p))
    return est


def fit_batch(rows):
    (a,b),(_,c)=gram(rows)
    d=a*c-b*b
    if d==0:
        return None
    wx,wy=(sum(p[i]*dot(p,TRUE) for p in rows) for i in range(2))
    return ((c*wx-b*wy)/d,(a*wy-b*wx)/d)


class Evidence(unittest.TestCase):
    def test_window_gramian_repeated_vs_alternating(self):
        repeated=[A]*12
        alternating=[A,B]*6
        for i in range(11):
            self.assertEqual(gram(repeated[i:i+2]),((2,0),(0,0)))
            self.assertEqual(gram(alternating[i:i+2]),((1,0),(0,1)))
            self.assertEqual(min_eig(gram(repeated[i:i+2])),0)
            self.assertEqual(min_eig(gram(alternating[i:i+2])),1)

    def test_same_fitting_outputs_different_estimates(self):
        repeated=[A]*50
        self.assertIsNone(fit_batch(repeated))
        point=adapt(repeated)
        self.assertEqual(point[1],5)
        self.assertEqual(dot(A,TRUE)-dot(A,point),F(2,2**50))
        self.assertEqual(dot(B,TRUE)-dot(B,point),-6)

    def test_alternation_exact_decay_and_batch_oracle(self):
        for cycles in (1,2,8):
            rows=[A,B]*cycles
            self.assertEqual(fit_batch(rows),TRUE)
            estimate=adapt(rows)
            self.assertEqual(estimate,(2-F(2,2**cycles),-1+F(6,2**cycles)))

    def test_finite_full_rank_does_not_imply_persistent(self):
        rows=[A,B]+[A]*20
        self.assertGreater(min_eig(gram(rows)),0)
        self.assertEqual(min_eig(gram(rows[-4:])),0)
        self.assertEqual(adapt(rows)[1],2)
        self.assertEqual(fit_batch(rows),TRUE)

    def test_near_parallel_conditional_metric(self):
        nearly=[(1,0),(1,F(1,100))]
        self.assertGreater(min_eig(gram(nearly)),0)
        self.assertLess(min_eig(gram(nearly)),.0001)
        self.assertEqual(fit_batch(nearly),TRUE)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for rows in ([A]*12,[A,B]*6,[A,B]+[A]*10):
            print(gram(rows),min_eig(gram(rows[-2:])),adapt(rows),fit_batch(rows))
    else:
        unittest.main()
