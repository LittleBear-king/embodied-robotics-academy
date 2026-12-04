"""Exact toy double-estimator metrics; no external data, networks or devices."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

SIGNS = tuple(product((-1, 1), repeat=2))


def pick(values, valid=(True,True)):
    if len(values) != len(valid) or not any(valid):
        raise ValueError("empty or invalid legal action set")
    return max((i for i, ok in enumerate(valid) if ok), key=lambda i: values[i])


def weighted_metric(rows):
    if sum((p for p,_ in rows), F(0)) != 1:
        raise ValueError("wrong mass")
    e = sum((p*y for p,y in rows), F(0))
    return e, sum((p*(y-e)**2 for p,y in rows), F(0))


def toy(mu, sa=1, sb=1, shared=F(0), anti=False):
    single, double = [], []
    for u in SIGNS:
        a = tuple(m+sa*x for m,x in zip(mu,u))
        i = pick(a)
        single.append((F(1,4), a[i]))
        for v in SIGNS:
            b = tuple(m+sb*x for m,x in zip(mu,v))
            double.append(((1-shared)/16, b[i]))
        corr = mu[i]+(-1 if anti else 1)*sb*u[i]
        double.append((shared/4, corr))
    return weighted_metric(single), weighted_metric(double)


def oracle(mu, sa, sb, shared):
    p, mean, raw2 = F(0), F(0), F(0)
    for x,y in SIGNS:
        # Direct event partition, not the selection routine of toy().
        left = mu[0]+sa*x >= mu[1]+sa*y
        m,u = (mu[0],x) if left else (mu[1],y)
        p += F(left,4)
        coupled = m+sb*u
        mean += (shared*coupled+(1-shared)*m)/4
        raw2 += (shared*coupled**2+(1-shared)*(m*m+sb*sb))/4
    return p, (mean,raw2-mean**2)


def exhaustive():
    n = 0
    for x,y,sa,sb,q in product((-1,0,2),(-1,0,2),(0,1,3),(0,1,3),(F(0),F(1,2),F(1))):
        observed = toy((x,y),sa,sb,q)[1]
        if observed != oracle((x,y),sa,sb,q)[1]:
            raise ValueError((x,y,sa,sb,q))
        n += 1
    return n


def update(choose, evaluate, mask, old, reward, gamma, alpha, terminal=False):
    if terminal:
        return None, F(reward), (1-alpha)*old+alpha*reward
    if len(choose) != len(evaluate):
        raise ValueError("table shapes differ")
    i = pick(choose,mask)
    target = reward+gamma*evaluate[i]
    return i,target,old+alpha*(target-old)


def report():
    a,b,m = (8,12,100),(9,4,120),(True,True,False)
    g = alpha = F(1,2)
    return {"equal_true":toy((0,0)), "unequal_true":toy((1,0)),
            "shared_eval_mean":toy((0,0),shared=F(1))[1][0],
            "anti_eval_mean":toy((0,0),shared=F(1),anti=True)[1][0],
            "update_a":update(a,b,m,4,2,g,alpha),
            "update_b":update(b,a,m,5,2,g,alpha),
            "terminal":update((),(),(),4,2,g,alpha,True),
            "own_max_mutant":update(a,a,m,4,2,g,alpha)[1],
            "evaluator_max_mutant":update(b,b,m,4,2,g,alpha)[1],
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_equal_true(self):
        self.assertEqual(toy((0,0)),((F(1,2),F(3,4)),(F(0),F(1))))

    def test_unequal_true(self):
        self.assertEqual(toy((1,0))[0][0],F(5,4))
        self.assertEqual(toy((1,0))[1][0],F(3,4))

    def test_dependent(self):
        self.assertEqual(report()["shared_eval_mean"], F(1,2))
        self.assertEqual(report()["anti_eval_mean"], F(-1,2))

    def test_roles(self):
        r = report()
        self.assertEqual(r["update_a"], (1,F(4),F(4)))
        self.assertEqual(r["update_b"], (0,F(6),F(11,2)))
        self.assertEqual((r["own_max_mutant"],r["evaluator_max_mutant"]), (8,F(13,2)))

    def test_terminal_and_invalid(self):
        self.assertEqual(report()["terminal"], (None, F(2), F(3)))
        with self.assertRaises(ValueError):
            update((99,), (100,), (False,), 2, 1, F(1,2), F(1,2))

    def test_oracle(self):
        self.assertEqual(exhaustive(),243)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
