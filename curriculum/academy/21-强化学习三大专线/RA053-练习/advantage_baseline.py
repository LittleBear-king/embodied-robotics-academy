"""Exact finite policy-gradient baseline calculations; no data or training."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def moment(p, q0, q1, b0, b1):
    x0 = -p*(q0-b0)
    x1 = (1-p)*(q1-b1)
    mu = (1-p)*x0+p*x1
    return mu,(1-p)*(x0-mu)**2+p*(x1-mu)**2


def batch(p,q0,q1,n,mode):
    if mode=="loo" and n<2:
        raise ValueError("leave-one-out baseline requires at least two independent draws")
    values=[]
    for path in product((0,1),repeat=n):
        k=sum(path)
        prob=p**k*(1-p)**(n-k)
        rewards=[q1 if a else q0 for a in path]
        total=sum(rewards)
        terms=[]
        for a,r in zip(path,rewards):
            b=(F(total,n) if mode=="self" else F(total-r,n-1) if mode=="loo" else F(0))
            terms.append((a-p)*(r-b))
        values.append(prob*sum(terms)/n)
    return sum(values)


def objective_diff(p,q0,q1):
    h=F(1,19)
    def j(x):
        return x*q1+(1-x)*q0
    return (j(p+h)-j(p-h))/(2*h)*p*(1-p)


P=F(1,4)


def report():
    return dict(raw=list(map(str,moment(P,1,5,0,0))),
                v=list(map(str,moment(P,1,5,2,2))),
                optimal=list(map(str,moment(P,1,5,4,4))),
                action_baseline=str(moment(P,1,5,0,8)[0]),
                self_batch=[str(batch(P,1,5,n,"self")) for n in (1,2,4)],
                leave_out=[str(batch(P,1,5,n,"loo")) for n in (2,4)],
                naive_delta="3/4", approximate_delta="-9/8", grid=4*3**3)


class Test(unittest.TestCase):
    def test_constant_baselines(self):
        for p,q0,q1,b in product((F(1,4),F(1,3),F(1,2),F(3,4)),range(-1,2),range(-1,2),range(-1,2)):
            self.assertEqual(moment(p,q0,q1,b,b)[0],objective_diff(p,q0,q1))

    def test_report(self):
        self.assertEqual(report(),dict(raw=["3/4","3"],v=["3/4","3/4"],optimal=["3/4","0"],
                                  action_baseline="-3/4",self_batch=["0","3/8","9/16"],
                                  leave_out=["3/4","3/4"],naive_delta="3/4",
                                  approximate_delta="-9/8",grid=108))

    def test_finite_batch(self):
        for p,q0,q1,n in product((F(1,4),F(1,2),F(3,4)),(-2,0,3),(-1,1),range(1,6)):
            v=objective_diff(p,q0,q1)
            self.assertEqual(batch(p,q0,q1,n,"self"),F(n-1,n)*v)
            if n>1:
                self.assertEqual(batch(p,q0,q1,n,"loo"),v)

    def test_loo_minimum(self):
        with self.assertRaises(ValueError):
            batch(P,1,5,1,"loo")

    def test_weighted_min(self):
        for p,q0,q1,b in product((F(1,4),F(1,2),F(3,4)),(-2,0,3),(-1,1),(-3,0,4)):
            opt=(1-p)*q1+p*q0
            self.assertEqual(moment(p,q0,q1,opt,opt)[1],0)
            self.assertGreaterEqual(moment(p,q0,q1,b,b)[1],moment(p,q0,q1,opt,opt)[1])

    def test_bootstrapped_error(self):
        # gamma=1/2, next-state errors +10 for action 0 and -10 for 1.
        q0,q1=1+F(10,2),5-F(10,2)
        self.assertEqual(str(moment(P,1,5,2,2)[0]),report()["naive_delta"])
        self.assertEqual(str(moment(P,q0,q1,2,2)[0]),report()["approximate_delta"])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
