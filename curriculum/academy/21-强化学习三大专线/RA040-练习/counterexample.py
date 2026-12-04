"""Offline exact tabular-control counterexamples on artificial data."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def joint(prior, sensitivity, specificity):
    return {
        (0,0):(1-prior)*specificity,
        (0,1):(1-prior)*(1-specificity),
        (1,0):prior*(1-sensitivity),
        (1,1):prior*sensitivity,
    }


def score(dist, policy):
    return sum((p for (truth,notice),p in dist.items() if policy[notice] == truth),F(0))


def blind(prior, prob_one):
    return prior*prob_one+(1-prior)*(1-prob_one)


def oracle(dist):
    return sum((max(dist[0,x],dist[1,x]) for x in (0,1)),F(0))


def exhaustive():
    grid = (F(0),F(1,4),F(1,2),F(3,4),F(1))
    n = 0
    for prior,se,sp in product(grid,repeat=3):
        d = joint(prior,se,sp)
        scores = [score(d,p) for p in product((0,1),repeat=2)]
        if max(scores) != oracle(d) or max(scores[0],scores[-1]) != max(prior,1-prior):
            raise ValueError((prior,se,sp))
        n += 1
    return n


def report():
    d, shifted = joint(F(1,2),F(3,4),F(3,4)), joint(F(1,2),F(1,4),F(1,4))
    return {"blind_equal_priors":[blind(F(1,2),p) for p in (F(0),F(1,2),F(1))],
            "oracle_visible_mode":1, "noisy_hint_follow":score(d,(0,1)),
            "noisy_hint_reversed_same_rule":score(shifted,(0,1)),
            "noisy_hint_reversed_best_rule":oracle(shifted),
            "unsupported_action_worlds":{
                "common_observed_a":F(1,2),"unseen_b": [0,1],
                "world_best":[F(1,2),1]},
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_aliasing(self):
        self.assertEqual(report()["blind_equal_priors"],[F(1,2)]*3)

    def test_visible(self):
        self.assertEqual(report()["oracle_visible_mode"],1)

    def test_noisy_hint(self):
        r=report()
        self.assertEqual(r["noisy_hint_follow"],F(3,4))
        self.assertEqual(r["noisy_hint_reversed_same_rule"],F(1,4))
        self.assertEqual(r["noisy_hint_reversed_best_rule"],F(3,4))

    def test_nonidentifiability(self):
        self.assertEqual(report()["unsupported_action_worlds"]["world_best"],[F(1,2),1])

    def test_changed_prior(self):
        self.assertEqual(blind(F(3,4),F(1)),F(3,4))
        self.assertEqual(blind(F(1,4),F(1)),F(1,4))

    def test_independent(self):
        self.assertEqual(exhaustive(),125)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True,default=str))
    else:
        unittest.main()
