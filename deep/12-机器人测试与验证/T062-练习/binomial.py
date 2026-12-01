"""Offline synthetic binomial arithmetic; assumptions are not device evidence."""
from fractions import Fraction as Q
from math import comb, expm1, log, log1p, sqrt, ceil
import sys
import unittest


def counts(k,n):
    if type(n) is not int or type(k) is not int or not 0<=k<=n or n==0:
        raise ValueError("need a positive valid independent-trial count")


def zero_failure_upper(n,alpha=.05):
    counts(0,n)
    if not 0<alpha<1:
        raise ValueError("invalid one-sided tail")
    return -expm1(log(alpha)/n)


def minimum_zero_for_bound(q,alpha=.05):
    if not 0<q<1 or not 0<alpha<1:
        raise ValueError("need proper fractions")
    n=ceil(log(alpha)/log1p(-q))
    while n>1 and zero_failure_upper(n-1,alpha)<=q:
        n-=1
    while zero_failure_upper(n,alpha)>q:
        n+=1
    return n


def wilson(k,n,z=1.959963984540054):
    counts(k,n)
    if not 0<z<10:
        raise ValueError("invalid teaching z")
    p=k/n
    base=1+z*z/n
    center=(p+z*z/(2*n))/base
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/base
    return max(0.,center-half),min(1.,center+half)


def exactly(k,n,p):
    counts(k,n)
    if not 0<=p<=1:
        raise ValueError("invalid probability")
    return comb(n,k)*p**k*(1-p)**(n-k)


class Checks(unittest.TestCase):
    def test_independent_rational_counts(self):
        self.assertEqual(exactly(3,4,Q(1,2)),Q(1,4))
        self.assertEqual(sum(exactly(k,4,Q(1,2)) for k in range(5)),1)

    def test_zero_is_not_certain(self):
        p=zero_failure_upper(20)
        self.assertAlmostEqual((1-p)**20,.05,places=12)
        self.assertAlmostEqual(p,.13910834066826516,places=12)
        self.assertGreater(zero_failure_upper(20),zero_failure_upper(100))

    def test_plan_is_minimum_not_rule_of_thumb(self):
        self.assertEqual(minimum_zero_for_bound(.01),299)
        self.assertGreater(Q(99,100)**298,Q(1,20))
        self.assertLessEqual(Q(99,100)**299,Q(1,20))

    def test_wilson_nonzero_and_distinct_contract(self):
        lo,hi=wilson(8,10)
        self.assertTrue(.48<lo<.50 and .94<hi<.95)
        l,u=wilson(20,20)
        self.assertLess(l,1.)
        self.assertAlmostEqual(u,1.)
        self.assertNotAlmostEqual(1-l,zero_failure_upper(20),places=3)

    def test_interval_endpoints_invert_score(self):
        z=1.959963984540054
        for k,n in ((8,10),(1,3),(20,20),(0,20)):
            for edge in wilson(k,n,z):
                if 1e-12<edge<1-1e-12:
                    self.assertAlmostEqual((k/n-edge)**2,z*z*edge*(1-edge)/n,places=12)

    def test_invalid_unobserved_not_counted(self):
        for k,n in ((0,0),(3,2),(True,3),(-1,3)):
            with self.assertRaises(ValueError): wilson(k,n)
        with self.assertRaises(ValueError): zero_failure_upper(10,alpha=1)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("8/10 Wilson two-sided",wilson(8,10))
        print("0 failures in 20, one-sided upper",zero_failure_upper(20))
        print("minimum n of zero failures for <=1% upper",minimum_zero_for_bound(.01))
    else:
        sys.exit("use --test or no argument")
