"""Finite population enumeration, synthetic signs only."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def variance(values):
    n = len(values)
    mean = sum(values, F(0))/n
    return sum(((x-mean)**2 for x in values), F(0))/n


def sign_estimates(groups):
    if not groups or not all(groups):
        raise ValueError("at least one coefficient per group")
    n = sum(map(len, groups))
    return [sum((s*x for s, group in zip(signs, groups) for x in group), F(0))/n
            for signs in product((-1, 1), repeat=len(groups))]


def variance_from_groups(groups):
    n = sum(map(len, groups))
    return F(sum(sum(group)**2 for group in groups), n*n)


def exhaustive():
    count = 0
    for shape in ((1,), (2,), (1, 2), (2, 2), (1, 1, 2), (2, 1, 2)):
        for coeff in product((-2, 0, 1), repeat=sum(shape)):
            cursor, groups = 0, []
            for k in shape:
                groups.append(coeff[cursor:cursor+k])
                cursor += k
            if variance(sign_estimates(groups)) != variance_from_groups(groups):
                raise ValueError((shape, coeff))
            count += 1
    return count


def report():
    cases = {
        "shared": ((1, 1), (1, 1)),
        "independent": ((1,), (1,), (1,), (1,)),
        "opposed": ((1, -1), (1, -1)),
    }
    return {"variance": {k: variance(sign_estimates(v)) for k, v in cases.items()},
            "naive_independent": F(1, 4),
            "paired_difference_var": {
                "shared_condition": variance([F(2), F(2)]),
                "independent_conditions": variance([F(-4), F(2), F(2), F(8)])
            },
            "oracle_comparisons": exhaustive()}


class Tests(unittest.TestCase):
    def test_three_cases(self):
        self.assertEqual(report()["variance"],
                         {"shared": F(1, 2), "independent": F(1, 4), "opposed": F(0)})

    def test_cluster_distribution(self):
        self.assertEqual(sign_estimates(((1, 1), (1, 1))), [-1, 0, 0, 1])
        self.assertEqual(sign_estimates(((1, -1), (1, -1))), [0, 0, 0, 0])

    def test_pairing(self):
        self.assertEqual(report()["paired_difference_var"],
                         {"shared_condition": F(0), "independent_conditions": F(18)})

    def test_unequal(self):
        self.assertEqual(variance(sign_estimates(((1,), (1, 1, 1)))), F(5, 8))
        self.assertEqual(variance(sign_estimates(((1,), (1,)))), F(1, 2))

    def test_independent_formula(self):
        self.assertEqual(exhaustive(), 444)

    def test_empty(self):
        with self.assertRaises(ValueError):
            sign_estimates(((),))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
