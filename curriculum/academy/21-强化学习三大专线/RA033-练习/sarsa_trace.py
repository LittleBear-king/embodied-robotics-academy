"""Exact SARSA records, artificial actions only."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

Q = {("x","a"):F(4),("y","a"):F(6),("y","b"):F(10),("y","c"):F(-2)}
G = A = F(1,2)


def step(q, pair, reward, successor, terminal, gamma, alpha):
    old = q[pair]
    if terminal:
        target = F(reward)
    else:
        if successor not in q:
            raise ValueError("missing observed successor action")
        target = reward + gamma*q[successor]
    return target, target-old, old+alpha*(target-old)


def replay(q, rows, gamma, alpha):
    q = q.copy()
    prev = None
    for pair, r, successor, terminal in rows:
        if prev is not None and pair != prev:
            raise ValueError("successor action does not match the next departure")
        if terminal and successor is not None:
            raise ValueError("terminal replay row cannot extend the episode")
        q[pair] = step(q, pair, r, successor, terminal, gamma, alpha)[2]
        prev = None if terminal else successor
    return q


def exhaustive():
    n = 0
    for old, r, nxt, gamma, alpha, end in product((-2,0,4),(-2,0,4),(-2,0,4),
                                                   (F(0),F(1,2),F(1)),
                                                   (F(0),F(1,2),F(1)), (False,True)):
        source, later = ("a","x"), ("b","x")
        q = {source:F(old), later:F(nxt)}
        tar, diff, new = step(q,source,r,later,end,gamma,alpha)
        reference = (1-alpha)*old + alpha*r + (0 if end else alpha*gamma*nxt)
        if new != reference or tar-old != diff or tar != step(q,source,r,later,end,gamma,F(1))[2]:
            raise ValueError((old,r,nxt,gamma,alpha,end))
        n += 1
    return n


def report():
    base = step(Q,("x","a"),2,("y","a"),False,G,A)
    mutant = step(Q,("x","a"),2,("y","b"),False,G,A)
    done = step(Q,("x","a"),2,None,True,G,A)
    q = replay(Q,((("x","a"),2,("y","a"),False),(("y","a"),8,None,True)),G,A)
    expectation = 2+G*sum((p*Q["y",k] for k,p in zip("abc",(F(1,10),F(4,5),F(1,10)))),F(0))
    return {"observed_a":base, "max_or_redrawn_b_mutant":mutant, "terminal":done,
            "expected_target":expectation, "two_row_replay":[q["x","a"],q["y","a"]],
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_actual(self):
        self.assertEqual(report()["observed_a"],(5,1,F(9,2)))

    def test_mutant(self):
        self.assertEqual(report()["max_or_redrawn_b_mutant"],(7,3,F(11,2)))
        self.assertEqual(report()["expected_target"],F(31,5))

    def test_terminal(self):
        self.assertEqual(report()["terminal"],(2,-2,3))

    def test_replay(self):
        self.assertEqual(report()["two_row_replay"],[F(9,2),7])
        with self.assertRaises(ValueError):
            replay(Q,((("x","a"),2,("y","b"),False),(("y","a"),8,None,True)),G,A)

    def test_missing(self):
        with self.assertRaises(ValueError):
            step(Q,("x","a"),2,None,False,G,A)

    def test_independent(self):
        self.assertEqual(exhaustive(),486)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
