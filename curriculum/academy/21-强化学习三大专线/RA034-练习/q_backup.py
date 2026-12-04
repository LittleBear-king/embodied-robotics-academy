"""Exact masked Q backup on artificial tables; no training or devices."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def q_backup(old, reward, next_scores, legal, terminal, gamma, alpha):
    if terminal:
        target = F(reward)
    else:
        if len(next_scores) != len(legal) or not any(legal):
            raise ValueError("nonterminal target has no valid action set")
        target = reward + gamma*max(q for q, ok in zip(next_scores, legal) if ok)
    error = target-old
    return target, error, old+alpha*error


def reference(old, reward, next_scores, legal, terminal, gamma, alpha):
    if terminal:
        tail = F(0)
    else:
        allowed = [q for q, ok in zip(next_scores, legal) if ok]
        tail = next(q for q in allowed if all(q >= other for other in allowed))
    return reward + gamma*tail, (1-alpha)*old + alpha*reward + alpha*gamma*tail


def exhaustive():
    n = 0
    for old,r,v,mask,end,g,a in product((-2,0,3),(-2,0,3),product((-2,0,3),repeat=3),
                                          product((False,True),repeat=3),(False,True),
                                          (F(0),F(1,2),F(1)),(F(0),F(1,2),F(1))):
        if not any(mask):
            continue
        tar, delta, new = q_backup(old,r,v,mask,end,g,a)
        target, update = reference(old,r,v,mask,end,g,a)
        if (tar,delta,new) != (target,target-old,update):
            raise ValueError((old,r,v,mask,end,g,a))
        n += 1
    return n


def report():
    scores, legal = (6,10,-2,99), (True,True,True,False)
    g = a = F(1,2)
    learned = q_backup(4,2,scores,legal,False,g,a)
    debug = {name: 2+g*scores[i] for i,name in enumerate(("a","b","c"))}
    return {"masked_q":learned, "behavior_action_targets_if_sarsa":debug,
            "unmasked_mutant":q_backup(4,2,scores,(True,)*4,False,g,a),
            "terminal":q_backup(4,2,(),(),True,g,a),
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_masked(self):
        self.assertEqual(report()["masked_q"],(7,3,F(11,2)))

    def test_behavior_not_the_backup(self):
        self.assertEqual(report()["behavior_action_targets_if_sarsa"],{"a":5,"b":7,"c":1})

    def test_unmasked(self):
        self.assertEqual(report()["unmasked_mutant"],(F(103,2),F(95,2),F(111,4)))

    def test_terminal(self):
        self.assertEqual(report()["terminal"],(2,-2,3))
        self.assertEqual(q_backup(4,2,(99,),(True,),True,F(1,2),F(1,2)),
                         report()["terminal"])

    def test_nonterminal_refuse(self):
        with self.assertRaises(ValueError):
            q_backup(4,2,(99,),(False,),False,F(1,2),F(1,2))

    def test_oracle(self):
        self.assertEqual(exhaustive(),30618)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
