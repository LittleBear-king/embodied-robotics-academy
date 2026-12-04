"""Exact scalar PPO surrogate calculations, no model, data or optimizer."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest


def ratio(new,old):
    if old<=0 or new<0:
        raise ValueError("ratio requires old support and nonnegative new probability")
    return F(new,old)


def objective(r,a,e):
    lo,hi=1-e,1+e
    clamped=min(hi,max(lo,r))
    return min(r*a,clamped*a)


def branches(r,a,e):
    if a>0:
        return a*min(r,1+e)
    if a<0:
        return a*max(r,1-e)
    return F(0)


def derivative(r,a,e):
    if (a>0 and r==1+e) or (a<0 and r==1-e):
        raise ValueError("active kink")
    if (a>0 and r>1+e) or (a<0 and r<1-e):
        return F(0)
    return a


def policy_objective(p,e,clipped=True):
    data=((ratio(p,F(1,2)),2),(ratio(1-p,F(1,2)),-1))
    values=[objective(r,a,e) if clipped else r*a for r,a in data]
    return sum(values)/2


def exact_kl_old_to_new(p):
    return -0.5*math.log(4*float(p*(1-p)))


def report():
    e=F(1,5)
    good=F(3,4)
    bad=F(1,4)
    extreme=F(99,100)
    return dict(good=[str(policy_objective(good,e)),str(policy_objective(good,e,False))],
                bad=[str(policy_objective(bad,e)),str(policy_objective(bad,e,False))],
                base=str(policy_objective(F(1,2),e)),
                plateau=str(policy_objective(extreme,e)),
                kl=round(exact_kl_old_to_new(extreme),12), grid=9*5*3)


class Test(unittest.TestCase):
    def test_grid(self):
        for r,a,e in product((F(i,4) for i in range(9)),(-2,-1,0,1,2),(F(1,5),F(1,4),F(1,2))):
            self.assertEqual(objective(r,a,e),branches(r,a,e))

    def test_diff(self):
        h=F(1,499)
        for r,a,e in product((F(i,4) for i in range(1,9)),(-2,0,3),(F(1,5),F(1,4))):
            if (a>0 and r==1+e) or (a<0 and r==1-e):
                with self.assertRaises(ValueError):
                    derivative(r,a,e)
            else:
                self.assertEqual((objective(r+h,a,e)-objective(r-h,a,e))/(2*h),
                                 derivative(r,a,e))

    def test_baseline(self):
        self.assertEqual(report()["good"],["4/5","5/4"])
        self.assertEqual(report()["bad"],["-1/4","-1/4"])
        self.assertEqual(report()["base"],"1/2")

    def test_aggregate_derivative(self):
        e=F(1,5)
        h=F(1,101)
        local=lambda p:(policy_objective(p+h,e)-policy_objective(p-h,e))/(2*h)
        self.assertEqual(local(F(1,4)),3)
        self.assertEqual(local(F(1,2)),3)
        self.assertEqual(local(F(3,4)),0)

    def test_plateau_not_kl_bound(self):
        self.assertEqual(report()["plateau"],"4/5")
        self.assertGreater(exact_kl_old_to_new(F(99,100)),1)
        self.assertGreater(exact_kl_old_to_new(F(999,1000)),exact_kl_old_to_new(F(99,100)))

    def test_support(self):
        self.assertEqual(ratio(0,F(1,2)),0)
        with self.assertRaises(ValueError):
            ratio(F(1,2),0)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
