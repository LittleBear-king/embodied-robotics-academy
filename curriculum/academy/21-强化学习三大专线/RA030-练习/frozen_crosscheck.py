"""Offline bridge from targets to residuals and traces, exact artificial data."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def backward(rewards, values, gamma, lam):
    q = gamma*lam
    errors = [r+gamma*values[i+1]-values[i] for i, r in enumerate(rewards)]
    if values[-1] != 0:
        raise ValueError("this complete-episode witness ends at zero")
    rolling = F(0)
    gap = []
    for error in reversed(errors):
        rolling = error+q*rolling
        gap.append(rolling)
    return errors, list(reversed(gap))


def explicit(rewards, values, gamma, lam):
    def end(start, n):
        stop = start+n
        return (sum((gamma**i*r for i, r in enumerate(rewards[start:stop])), F(0))
                +gamma**n*values[stop])
    out = []
    for start in range(len(rewards)):
        remaining = len(rewards)-start
        total = lam**(remaining-1)*end(start, remaining)
        total += sum(((1-lam)*lam**(n-1)*end(start, n)
                      for n in range(1, remaining)), F(0))
        out.append(total-values[start])
    return out


def exhaustive():
    count = 0
    for n in range(1, 5):
        for r, v, g, l in product(product((-1, 0, 2), repeat=n),
                                   product((0, 4), repeat=n),
                                   (F(0), F(1, 2), F(1)), (F(0), F(1, 2), F(1))):
            v += (0,)
            if backward(r, v, g, l)[1] != explicit(r, v, g, l):
                raise ValueError((r, v, g, l))
            count += 1
    return count


def report():
    r, v, g, l = (2, -2, 8), (4, 6, 10, 0), F(1, 2), F(1, 2)
    d, targets = backward(r, v, g, l)
    mutated = (2, -2, 12)
    _, changed = backward(mutated, v, g, l)
    return {"deltas": d, "per_departure_gap": targets,
            "terminal_reward_impulse": [y-x for x, y in zip(targets, changed)],
            "start_nstep": [r[0]+g*v[1], r[0]+g*r[1]+g*g*v[2],
                            sum((g**i*x for i, x in enumerate(r)), F(0))],
            "cut_good_target": r[1]+g*v[2], "cut_done_mutant": r[1],
            "oracle_comparisons": exhaustive()}


class Tests(unittest.TestCase):
    def test_targets(self):
        got = report()
        self.assertEqual(got["start_nstep"], [5, F(7, 2), 3])
        self.assertEqual(got["deltas"], [1, -3, -2])

    def test_trace(self):
        self.assertEqual(report()["per_departure_gap"], [F(1, 8), F(-7, 2), -2])

    def test_impulse(self):
        self.assertEqual(report()["terminal_reward_impulse"], [F(1, 4), 1, 4])

    def test_cut_mutation(self):
        got = report()
        self.assertEqual(got["cut_good_target"] - got["cut_done_mutant"], 5)

    def test_validation(self):
        with self.assertRaises(ValueError):
            backward((1,), (0, 5), F(1, 2), F(1, 2))

    def test_oracle(self):
        self.assertEqual(exhaustive(), 13986)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
