"""Exact synthetic dependence, chronological sampling, and replica variance."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def moments(pairs):
    mu = sum(x * p for x, p in pairs)
    return mu, sum(p * (x - mu) ** 2 for x, p in pairs)


def ensemble(n, same):
    for trace in product((-1, 1), repeat=n):
        p = F(1, 2)
        for x, y in zip(trace, trace[1:]):
            p *= same if x == y else 1 - same
        yield F(sum(trace), n), p


def markov_formula(n, same):
    rho = 2 * same - 1
    return F(n + 2 * sum((n-h) * rho**h for h in range(1, n)), n*n)


def replay_reference(n=4, same=F(3, 4)):
    # Two independent with-replacement indices conditional on each finite trace.
    pairs = []
    for trace in product((-1, 1), repeat=n):
        p = F(1, 2)
        for x, y in zip(trace, trace[1:]):
            p *= same if x == y else 1 - same
        pairs.extend((F(trace[i] + trace[j], 2), p / (n*n)) for i, j in product(range(n), repeat=2))
    return moments(pairs)


def grouped_split():
    train_frames = (("a", -1), ("b", 1))
    validation_frames = (("a", -1), ("b", 1))
    heldout_group = (("c", -1), ("d", 1))
    lookup = dict(train_frames)
    def hits(rows):
        return sum(lookup.get(key, 1) == y for key, y in rows)
    return hits(validation_frames), hits(heldout_group)


def report():
    n, same = 4, F(3, 4)
    return dict(markov=str(markov_formula(n, same)), iid=str(markov_formula(n, F(1, 2))),
                common=str(markov_formula(n, F(1))), alternating=str(markov_formula(n, F(0))),
                two_replay=str(replay_reference()[1]), prefix_one=str(markov_formula(1, same)),
                split_hits=grouped_split(), grid=6 * 5)


class Checks(unittest.TestCase):
    def test_paths_vs_covariance(self):
        for n, same in product(range(1, 7), (F(0), F(1, 4), F(1, 2), F(3, 4), F(1))):
            pairs = tuple(ensemble(n, same))
            self.assertEqual(sum(p for x, p in pairs), 1)
            self.assertEqual(moments(pairs), (0, markov_formula(n, same)))

    def test_conditioning(self):
        for n, same in product(range(1, 6), (F(0), F(1, 4), F(1, 2), F(3, 4), F(1))):
            v = markov_formula(n, same)
            self.assertEqual(replay_reference(n, same), (0, (1 - v) / 2 + v))

    def test_baseline(self):
        self.assertEqual(report(), dict(markov="33/64", iid="1/4", common="1", alternating="0",
                                        two_replay="97/128", prefix_one="1",
                                        split_hits=(2, 1), grid=30))

    def test_permutation_does_not_fix_run_mean(self):
        trace = (1, 1, 1, -1)
        self.assertEqual(F(sum(trace), len(trace)), F(1, 2))
        perm = (trace[0], trace[3], trace[1], trace[2])
        self.assertNotEqual(list(zip(trace, trace[1:])), list(zip(perm, perm[1:])))
        self.assertEqual(F(sum(perm), len(perm)), F(1, 2))

    def test_paired_common_noise(self):
        a = ((1, F(1, 2)), (3, F(1, 2)))
        b = ((0, F(1, 2)), (2, F(1, 2)))
        paired = [(x-y, p) for (x, p), (y, _) in zip(a, b)]
        independent = [(x-y, p*q) for (x,p), (y,q) in product(a,b)]
        self.assertEqual(moments(paired), (1, 0))
        self.assertEqual(moments(independent), (1, 2))

    def test_split(self):
        self.assertEqual(grouped_split(), (2, 1))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
