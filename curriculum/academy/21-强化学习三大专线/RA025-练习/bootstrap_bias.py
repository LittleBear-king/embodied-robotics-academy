"""Exact arithmetic for a synthetic two-branch decision process."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest

BRANCH = {"b": (0, (2, 6)), "c": (2, (0, 2))}
G = F(1, 2)


def mean(xs):
    return sum(xs, F(0)) / len(xs)


def stats(y, truth):
    m = mean(y)
    return {"mean": m, "bias": m - truth, "var": mean([(x-m)**2 for x in y]),
            "mse": mean([(x-truth)**2 for x in y])}


def rows(v, g):
    return [(s, r + g * z, r + g * v[s])
            for s, (r, tail) in BRANCH.items() for z in tail]


def case(v, g):
    a = rows(v, g)
    u = mean([mc for _, mc, _ in a])
    return {"truth": u, "mc": stats([mc for _, mc, _ in a], u),
            "td": stats([td for _, _, td in a], u),
            "branch_bias": {s: mean([td-mc for k, mc, td in a if k == s])
                            for s in BRANCH}}


def exhaustive():
    n = 0
    for b, c, gamma in product(range(-3, 8), range(-3, 8), (F(0), F(1, 2), F(1))):
        got = case({"b": b, "c": c}, gamma)
        biases = {"b": gamma * (b-4), "c": gamma * (c-1)}
        var = (gamma * b - (2 + gamma * c)) ** 2 / 4
        bias = (biases["b"] + biases["c"]) / 2
        if got["truth"] != 1 + F(5, 2) * gamma:
            raise ValueError("incorrect exact truth")
        if got["branch_bias"] != biases or got["td"] != {
            "mean": got["truth"] + bias, "bias": bias, "var": var, "mse": var + bias**2
        }:
            raise ValueError((b, c, gamma, got))
        if got["mc"]["mse"] != got["mc"]["var"] or got["mc"]["bias"] != 0:
            raise ValueError("wrong MC reference")
        n += 1
    return n


def report():
    return {"truth_frozen": case({"b": 4, "c": 1}, G),
            "opposed_error": case({"b": 6, "c": -1}, G),
            "same_error": case({"b": 6, "c": 3}, G),
            "oracle_parameter_combinations": exhaustive()}


class Tests(unittest.TestCase):
    def test_exact_mc(self):
        r = report()["opposed_error"]
        self.assertEqual(r["truth"], F(9, 4))
        self.assertEqual(r["mc"], {"mean": F(9, 4), "bias": 0, "var": F(11, 16),
                                    "mse": F(11, 16)})

    def test_opposed(self):
        r = report()["opposed_error"]
        self.assertEqual(r["branch_bias"], {"b": 1, "c": -1})
        self.assertEqual(r["td"]["bias"], 0)
        self.assertEqual(r["td"]["mse"], F(9, 16))

    def test_same(self):
        r = report()["same_error"]
        self.assertEqual(r["branch_bias"], {"b": 1, "c": 1})
        self.assertEqual(r["td"]["bias"], 1)
        self.assertEqual(r["td"]["mse"], F(17, 16))

    def test_truth_table(self):
        r = report()["truth_frozen"]
        self.assertEqual(r["td"]["bias"], 0)
        self.assertEqual(r["td"]["var"], F(1, 16))

    def test_independent_formulas(self):
        self.assertEqual(exhaustive(), 363)

    def test_no_bootstrap_when_zero_discount(self):
        a = case({"b": 99, "c": -12}, 0)
        self.assertEqual(a["branch_bias"], {"b": 0, "c": 0})
        self.assertEqual(a["td"], a["mc"])


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
