"""Offline exact epsilon-greedy audit on invented action labels."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

Q = (4, 4, 1, 100)
M = (True, True, True, False)
E = F(3, 10)


def policy(q, legal, epsilon, fixed=False):
    if len(q) != len(legal) or not any(legal) or not 0 <= epsilon <= 1:
        raise ValueError("invalid action-set contract")
    eligible = tuple(i for i, allowed in enumerate(legal) if allowed)
    high = max(q[i] for i in eligible)
    greedy = tuple(i for i in eligible if q[i] == high)
    if fixed:
        greedy = greedy[:1]
    return tuple((epsilon/len(eligible) if i in eligible else F(0)) +
                 ((1-epsilon)/len(greedy) if i in greedy else F(0))
                 for i in range(len(q)))


def tickets(q, legal, epsilon):
    allowed = [i for i, ok in enumerate(legal) if ok]
    winners = [i for i in allowed if all(q[i] >= q[j] for j in allowed)]
    counts = [0]*len(q)
    total = 0
    for z, i, j in product(range(epsilon.denominator), allowed, winners):
        counts[i if z < epsilon.numerator else j] += 1
        total += 1
    return tuple(F(c, total) for c in counts)


def exhaustive():
    n = 0
    for q, mask in product(product((-1, 0, 2), repeat=4), product((False, True), repeat=4)):
        if not any(mask):
            continue
        for eps in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
            regular = policy(q, mask, eps)
            if regular != tickets(q, mask, eps):
                raise ValueError((q, mask, eps))
            n += 1
    return n


def report():
    baseline = policy(Q, M, E)
    p = baseline[2]
    return {"uniform_tie": baseline, "fixed_tie": policy(Q, M, E, fixed=True),
            "epsilon_zero": policy(Q, M, F(0)), "epsilon_one": policy(Q, M, F(1)),
            "three_opportunities_hit": 1-(1-p)**3,
            "two_gate_path": p*p,
            "masked_explore_mutant_forbidden_mass": E/4,
            "oracle_cases": exhaustive()}


class Tests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(policy(Q, M, E), (F(9, 20), F(9, 20), F(1, 10), F(0)))

    def test_fixed_tie(self):
        self.assertEqual(policy(Q, M, E, fixed=True), (F(4, 5), F(1, 10), F(1, 10), F(0)))

    def test_endpoints(self):
        self.assertEqual(policy(Q, M, F(0)), (F(1, 2), F(1, 2), F(0), F(0)))
        self.assertEqual(policy(Q, M, F(1)), (F(1, 3), F(1, 3), F(1, 3), F(0)))
        self.assertEqual(policy(Q, (False, True, False, False), E), (F(0), F(1), F(0), F(0)))

    def test_coverage(self):
        r = report()
        self.assertEqual(r["three_opportunities_hit"], F(271, 1000))
        self.assertEqual(r["two_gate_path"], F(1, 100))
        self.assertEqual(r["masked_explore_mutant_forbidden_mass"], F(3, 40))

    def test_reject(self):
        with self.assertRaises(ValueError):
            policy(Q, (False,)*4, E)
        with self.assertRaises(ValueError):
            policy(Q, M, F(2))
        with self.assertRaises(ValueError):
            policy(Q, M[:3], E)

    def test_independent(self):
        self.assertEqual(exhaustive(), 6075)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
