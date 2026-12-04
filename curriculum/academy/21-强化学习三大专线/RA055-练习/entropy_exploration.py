"""Pure finite trajectory entropy plus a scalar objective audit."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest


def entropy_bits(weights):
    return -sum(float(p)*math.log2(p) for p in weights if p)


def enumerate_chain(n, same):
    rows={}
    for trace in product((0,1),repeat=n):
        p=F(1,2)
        for a,b in zip(trace,trace[1:]):
            p *= same if a==b else 1-same
        rows[trace]=p
    return rows


def soft_choice(q0,q1,alpha):
    if alpha<=0:
        raise ValueError("positive temperature required by this formula")
    x=(q1-q0)/alpha
    if x>=0:
        return 1/(1+math.exp(-x))
    v=math.exp(x)
    return v/(1+v)


def objective(q0,q1,p,alpha):
    return (1-p)*q0+p*q1+alpha*math.log(2)*entropy_bits((p,1-p))


def binary_grid(q0,q1,alpha):
    return max(range(1001),key=lambda k:objective(q0,q1,k/1000,alpha))/1000


def report():
    n=4
    a=enumerate_chain(n,F(1))
    b=enumerate_chain(n,F(1,2))
    return dict(marginal_bits=[1,1], joint_bits=[int(entropy_bits(a.values())),int(entropy_bits(b.values()))],
                all_one=[str(a[(1,)*4]),str(b[(1,)*4])],
                alternate=[str(a[(0,1,0,1)]),str(b[(0,1,0,1)])],
                optimal=round(soft_choice(0,math.log(3),1),12),
                grid=6*5, objective_grid=3*3*3)


class Test(unittest.TestCase):
    def test_trajectory_chain(self):
        for n,p in product(range(1,7),(F(0),F(1,4),F(1,2),F(3,4),F(1))):
            d=enumerate_chain(n,p)
            self.assertEqual(sum(d.values()),1)
            self.assertTrue(all(sum(w for r,w in d.items() if r[i])==F(1,2) for i in range(n)))
            self.assertAlmostEqual(entropy_bits(d.values()),1+(n-1)*entropy_bits((p,1-p)),places=11)

    def test_paths(self):
        self.assertEqual(report()["all_one"],["1/2","1/16"])
        self.assertEqual(report()["alternate"],["0","1/16"])
        self.assertEqual(report()["joint_bits"],[1,4])

    def test_temperature_grid(self):
        for x,y,t in product((-1,0,2),(-1,0,1),(0.5,1.,2.)):
            self.assertLess(abs(soft_choice(x,y,t)-binary_grid(x,y,t)),0.001)

    def test_shift(self):
        self.assertAlmostEqual(soft_choice(0,math.log(3),1),0.75)
        self.assertAlmostEqual(soft_choice(1000,1000+math.log(3),1),0.75,places=12)

    def test_degenerate_and_invalid(self):
        self.assertEqual(entropy_bits((1,0)),0.)
        self.assertEqual(soft_choice(0,0,1),0.5)
        with self.assertRaises(ValueError):
            soft_choice(0,1,0)

    def test_reward_vs_regularized(self):
        p=soft_choice(0,math.log(3),1)
        self.assertLess(p*math.log(3), math.log(3))
        self.assertGreater(objective(0,math.log(3),p,1),objective(0,math.log(3),1,1))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
