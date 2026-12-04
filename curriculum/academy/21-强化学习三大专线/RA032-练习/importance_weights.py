"""Exact offline importance weights on artificial action tuples."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest

B = (F(4,5), F(1,10), F(1,10))
P = (F(9,20), F(9,20), F(1,10))
R = (2,6,-1)


def ratio(b, p):
    if len(b) != len(p) or not b or min(b+p) < 0 or sum(b) != 1 or sum(p) != 1:
        raise ValueError("invalid distribution")
    if any(x == 0 and y > 0 for x, y in zip(b,p)):
        raise ValueError("unsupported target action")
    return tuple(y/x if x else None for x,y in zip(b,p))


def estimates(weights, returns):
    if not weights or len(weights) != len(returns):
        raise ValueError("invalid observations")
    s = sum((w*r for w,r in zip(weights,returns)), F(0))
    return s/len(returns), s/sum(weights) if sum(weights) else None


def expectation(prob, values):
    return sum((p*v for p,v in zip(prob,values)), F(0))


def trajectory_verify(n, b, p):
    weights = ratio(b,p)
    f, g = F(0), F(0)
    for xs in product(range(len(b)), repeat=n):
        z = sum(((-1)**j * (i+1) for j,i in enumerate(xs)))
        f += math.prod(b[i] for i in xs)*math.prod(weights[i] for i in xs)*z
        g += math.prod(p[i] for i in xs)*z
    if f != g:
        raise ValueError((n,b,p,f,g))


def exhaustive():
    total = 0
    for n,k,l in product(range(1,5), range(1,6), range(6)):
        b,p = (F(k,6), F(6-k,6)), (F(l,5), F(5-l,5))
        trajectory_verify(n,b,p)
        total += 1
    return total


def report():
    w = ratio(B,P)
    obs = (0,0,1,2)
    answer = estimates(tuple(w[i] for i in obs), tuple(R[i] for i in obs))
    return {"weights": w, "true_target": expectation(P,R),
            "behavior_mean": expectation(B,R),
            "expected_ordinary": expectation(B, tuple(x*y for x,y in zip(w,R))),
            "single_sample_self_normalized_expected": expectation(B, R),
            "fixed_records": answer,
            "clipped_ordinary_mean": expectation(B, tuple(min(F(2),x)*y for x,y in zip(w,R))),
            "two_gates_weight": F(100), "two_gates_variance": F(99),
            "path_oracle_cases": exhaustive()}


class Tests(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(ratio(B,P), (F(9,16), F(9,2), F(1)))
        self.assertEqual(expectation(B,ratio(B,P)), 1)

    def test_means(self):
        a = report()
        self.assertEqual((a["true_target"], a["expected_ordinary"]), (F(7,2),F(7,2)))
        self.assertEqual(a["single_sample_self_normalized_expected"], F(21,10))
        self.assertEqual(a["clipped_ordinary_mean"], 2)

    def test_fixed(self):
        self.assertEqual(report()["fixed_records"], (F(113,16), F(226,53)))

    def test_lack_of_support(self):
        with self.assertRaises(ValueError):
            ratio((F(1),F(0)), (F(0),F(1)))
        self.assertEqual(ratio((F(1),F(0)), (F(1),F(0))), (F(1),None))

    def test_zero_mass(self):
        self.assertEqual(estimates((F(0),),(10,)), (F(0),None))

    def test_independent_path(self):
        self.assertEqual(exhaustive(),120)
        self.assertEqual(variance_two_gates(), F(99))


def variance_two_gates():
    return sum(((x-1)**2 for x in [100]+[0]*99), F(0))/100


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
