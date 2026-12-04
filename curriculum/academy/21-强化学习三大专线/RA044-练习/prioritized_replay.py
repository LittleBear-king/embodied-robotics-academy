"""Exact finite classroom probabilities. No external source or training."""
import json
import sys
import unittest
from fractions import Fraction as F
from itertools import product


def distribution(priority):
    if not priority or min(priority) <= 0:
        raise ValueError("require complete positive support for this protocol")
    return tuple(F(x, sum(priority)) for x in priority)


def moments(prob, values, scheme):
    n = len(prob)
    coeff = tuple(1 / (n * p) for p in prob)
    table = dict(raw=(F(1),) * n, exact=coeff,
                 clip=tuple(min(1, w) for w in coeff),
                 maxnorm=tuple(w / max(coeff) for w in coeff))
    z = tuple(x * a for x, a in zip(values, table[scheme]))
    mean = sum(p * x for p, x in zip(prob, z))
    return mean, sum(p * (x - mean) ** 2 for p, x in zip(prob, z))


def ticket_reference(priority, values):
    # Integer tickets reproduce actual sampling. Independent of moments().
    tickets = [F(x * sum(priority), len(priority) * p)
               for p, x in zip(priority, values) for _ in range(p)]
    return F(sum(tickets), len(tickets)), (F(sum(t * t for t in tickets), len(tickets))
                                          - F(sum(tickets), len(tickets)) ** 2)


def literal_probability(nums):
    """Build full ticket tape and count first entries independently."""
    tape = [i for i, mass in enumerate(nums) for _ in range(mass)]
    return tuple(F(tape.count(i), len(tape)) for i in range(len(nums)))


def report():
    p = distribution((1, 3))
    vals = (-4, 2)
    return dict(exact=list(map(str, moments(p, vals, "exact"))),
                naive=list(map(str, moments(p, vals, "raw"))),
                clipped=str(moments(p, vals, "clip")[0]),
                normalized=str(moments(p, vals, "maxnorm")[0]),
                wrong_version=str(sum(q * F(x, 2 * other) for q, x, other in
                                      zip(p, vals, reversed(p)))),
                q=list(map(str, p)),
                case_count=3**2 * 5**2)


class Checks(unittest.TestCase):
    def test_reference(self):
        for x, y, a, b in product(range(1, 4), range(1, 4), range(-2, 3), range(-2, 3)):
            self.assertEqual(moments(distribution((x, y)), (a, b), "exact"),
                             ticket_reference((x, y), (a, b)))

    def test_tape(self):
        for masses in product(range(1, 5), repeat=3):
            self.assertEqual(distribution(masses), literal_probability(masses))

    def test_baseline(self):
        self.assertEqual(report()["exact"], ["-1", "49/3"])
        self.assertEqual(report()["naive"], ["1/2", "27/4"])
        self.assertEqual(moments(distribution((1, 1)), (-4, 2), "raw"), (-1, 9))
        self.assertEqual(report()["clipped"], "0")
        self.assertEqual(report()["normalized"], "-1/2")

    def test_version(self):
        self.assertEqual(report()["wrong_version"], "7/3")
        self.assertNotEqual(report()["wrong_version"], report()["exact"][0])

    def test_support(self):
        for p in ((), (0, 3), (-1, 2)):
            with self.assertRaises(ValueError):
                distribution(p)

    def test_without_replacement(self):
        # For two draws from weights 1:3, second draw is the remainder.
        # Both selected record identities occur in every realized batch.
        p = distribution((1, 3))
        orders = ((-4, 2), (2, -4))
        self.assertEqual(sum(q * F(sum(o), 2) for q, o in zip(p, orders)), -1)
        # Incorrectly reuse first-draw weights for both positions.
        self.assertEqual((F(-4, 2 * p[0]) + F(2, 2 * p[1])) / 2, F(-10, 3))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
