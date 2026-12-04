"""Finite rational likelihood-ratio checks without data, training, or dependencies."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def table(p):
    if not 0 < p < 1:
        raise ValueError("interior probability required")
    for a, b in product((0, 1), repeat=2):
        yield a, b, (p if a else 1-p) * (p if b else 1-p)


def components(p, gamma, bonus, mode):
    values = [F(0), F(0)]
    for a, b, prob in table(p):
        first, second = a, bonus*a*b
        total = first + gamma*second
        score0, score1 = a-p, b-p
        if mode == "full":
            weights = total, total
        elif mode == "causal":
            weights = total, gamma*second
        elif mode == "drop_outer":
            weights = total, second
        else:
            raise ValueError("unknown estimator")
        values[0] += prob * score0 * weights[0]
        values[1] += prob * score1 * weights[1]
    return tuple(values)


def difference(p, gamma, bonus):
    # Independent objective and exact central difference of its quadratic.
    h = F(1, 37)
    def objective(x):
        return x + gamma*bonus*x*x
    return (objective(p+h) - objective(p-h))/(2*h) * p*(1-p)


def pair_sampling(p, behavior, gamma, bonus):
    if not 0 < behavior < 1:
        raise ValueError("target paths lack behavior support")
    total = F(0)
    for a,b,old in table(behavior):
        new = (p if a else 1-p)*(p if b else 1-p)
        total += old*(new/old)*(a+b-2*p)*(a+gamma*bonus*a*b)
    return total


def report():
    p, gamma, bonus = F(1,4), F(1,2), 2
    causal = components(p,gamma,bonus,"causal")
    return dict(methods=list(map(str,(sum(causal),difference(p,gamma,bonus),
                   pair_sampling(p,F(3,4),gamma,bonus)))),
                pieces=list(map(str,causal)),
                wrong_discount=str(sum(components(p,gamma,bonus,"drop_outer"))),
                removed_past=str(sum(prob*(b-p)*a for a,b,prob in table(p))),
                grid=5*3*4)


class Test(unittest.TestCase):
    def test_three_paths(self):
        for p,g,b in product((F(1,i) for i in range(2,7)), (F(0),F(1,2),F(1)), (-2,0,1,3)):
            self.assertEqual(sum(components(p,g,b,"causal")),difference(p,g,b))
            self.assertEqual(components(p,g,b,"causal"),components(p,g,b,"full"))
            self.assertEqual(pair_sampling(p,F(3,4),g,b),difference(p,g,b))

    def test_base(self):
        self.assertEqual(report(),dict(methods=["9/32"]*3,pieces=["15/64","3/64"],
                                      wrong_discount="21/64",removed_past="0",grid=60))

    def test_no_support(self):
        with self.assertRaises(ValueError):
            pair_sampling(F(1,4),F(0),F(1,2),2)
        with self.assertRaises(ValueError):
            pair_sampling(F(1,4),F(1),F(1,2),2)

    def test_score_mean(self):
        for p in (F(1,4),F(1,2),F(3,4)):
            self.assertEqual(sum((a+b-2*p)*prob for a,b,prob in table(p)),0)
            self.assertEqual(sum((b-p)*(10+a)*prob for a,b,prob in table(p)),0)

    def test_actor_environment_parameter(self):
        # Same Bernoulli parameter also adds a direct reward p to all paths.
        p = F(1,4)
        score_only = sum(prob*(a+b-2*p)*(a+a*b+p) for a,b,prob in table(p))
        self.assertEqual(score_only,F(9,32))
        self.assertEqual(score_only+p*(1-p),F(15,32))

    def test_weights_mismatch(self):
        p, old = F(1,4),F(3,4)
        raw = sum(prob*(a+b-2*p)*(a+a*b) for a,b,prob in table(old))
        self.assertEqual(raw,F(57,32))
        self.assertNotEqual(raw,difference(p,F(1,2),2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
