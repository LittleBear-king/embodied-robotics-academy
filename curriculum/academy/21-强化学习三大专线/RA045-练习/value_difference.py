"""Exact synthetic finite differences; never reads a dataset or runs training."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def analytic(w, x, z, reward, discount, target=None):
    # If target is fixed, only current value depends on w; otherwise both do.
    r = dot(w, x) - (reward + discount * (dot(w, z) if target is None else target))
    return tuple(r * (a - discount * b if target is None else a) for a, b in zip(x, z))


def finite(w, x, z, reward, discount, target=None):
    def loss(v):
        y = reward + discount * (dot(v, z) if target is None else target)
        return (dot(v, x) - y) ** 2 / 2
    def shifted(i, s):
        return tuple(v + (s if i == j else F(0)) for j, v in enumerate(w))
    eps = F(1, 17)
    return tuple((loss(shifted(i, eps)) - loss(shifted(i, -eps))) / (2 * eps)
                 for i in range(len(w)))


def score(p, values, baseline):
    # Binary policy log-odds derivative with probability p.
    return p * (1 - p) * (values[0] - baseline[0]) + (1 - p) * (-p) * (
        values[1] - baseline[1])


def odds_difference(p, values):
    # Exact symmetric difference quotient for the objective in odds, with the
    # known denominator factor removed; multiply by odds for logit derivative.
    u, eps = p / (1 - p), F(1, 31)
    def j(v):
        return (v * values[0] + values[1]) / (1 + v)
    delta = (j(u + eps) - j(u - eps)) / (2 * eps)
    return u * delta * ((1 + u) ** 2 - eps**2) / (1 + u) ** 2


def report():
    w, x, z, g = (1, 1), (1, 2), (2, 1), F(1, 2)
    p = F(1, 4)
    return dict(fixed=list(map(str, analytic(w, x, z, 1, g, 6))),
                anchored=list(map(str, analytic(w, x, z, 1, g, 3))),
                residual=list(map(str, analytic(w, x, z, 1, g))),
                pg=str(score(p, (5, 1), (2, 2))),
                biased_baseline=str(score(p, (5, 1), (8, 0))),
                value_cases=3 * 3 * 3 * 3 * 2,
                policy_cases=3 * 3 * 3 * 3)


class Tests(unittest.TestCase):
    def test_value_paths(self):
        for a, b, r, gam, tgt in product((-1, 0, 1), repeat=5):
            if tgt == 1:
                continue
            w, x, z = (a, b), (1, 2), (2, -1)
            discount = F(gam + 1, 4)
            target = None if tgt < 0 else F(3)
            self.assertEqual(analytic(w, x, z, r, discount, target),
                             finite(w, x, z, r, discount, target))

    def test_two_semantics_at_same_point(self):
        self.assertEqual(report()["fixed"], ["-1", "-2"])
        self.assertEqual(report()["anchored"], ["1/2", "1"])
        self.assertEqual(report()["residual"], ["0", "3/4"])

    def test_policy_reference(self):
        for p, q_a, q_b, b in product((F(1, 4), F(1, 2), F(3, 4)),
                                       (-1, 0, 1), (-1, 0, 1), (-2, 0, 2)):
            self.assertEqual(score(p, (q_a, q_b), (b, b)), odds_difference(p, (q_a, q_b)))

    def test_policy_baseline_mutation(self):
        self.assertEqual(report()["pg"], "3/4")
        self.assertEqual(report()["biased_baseline"], "-3/4")

    def test_terminal_mask(self):
        w, x = (1, 1), (1, 2)
        self.assertEqual(analytic(w, x, (2, 1), 1, F(0)), (2, 4))
        self.assertEqual(analytic(w, x, (2, 1), 1, F(0), 999), (2, 4))

    def test_fixed_step(self):
        w, x, z, gamma = (1, 1), (1, 2), (2, 1), F(1, 2)
        g = analytic(w, x, z, 1, gamma, 6)
        next_w = tuple(a - F(1, 4) * b for a, b in zip(w, g))
        self.assertEqual(next_w, (F(5, 4), F(3, 2)))
        self.assertEqual(dot(next_w, x), F(17, 4))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
