import itertools
import json
import math
import sys
import unittest
from fractions import Fraction as F


def log_f(x):
    return math.log(x.numerator) - math.log(x.denominator)


def valid(p, q):
    if len(p) != len(q) or not p or any(x < 0 for x in p + q) or sum(p) != 1 or sum(q) != 1:
        raise ValueError("invalid distributions on common named alphabet")


def exact(p, q):
    valid(p, q)
    if any(a and not b for a, b in zip(p, q)):
        return math.inf
    return math.fsum(float(a) * log_f(a / b) for a, b in zip(p, q) if a)


def estimators(p, q, counts):
    valid(p, q)
    if len(counts) != len(p) or any(type(n) is not int or n < 0 for n in counts) or not sum(counts):
        raise ValueError("invalid old-policy counts")
    if any(n and (not a or not b) for a, b, n in zip(p, q, counts)):
        raise ValueError("unsupported observed log-ratio")
    vals = [(n, b / a) for a, b, n in zip(p, q, counts) if n]
    return (math.fsum(-n * log_f(r) for n, r in vals) / sum(counts),
            math.fsum(n * (float(r - 1) - log_f(r)) for n, r in vals) / sum(counts))


def sampling_moments(p, q, n):
    if n <= 0:
        raise ValueError("invalid sample count")
    exact(p, q)
    if any(a and not b for a, b in zip(p, q)):
        raise ValueError("infinite KL")
    rows = [(float(a), b / a) for a, b in zip(p, q) if a]
    m1, m3 = [], []
    for selector, means in ((lambda r: -log_f(r), m1), (lambda r: float(r - 1) - log_f(r), m3)):
        mean = math.fsum(w * selector(r) for w, r in rows)
        var = math.fsum(w * (selector(r) - mean)**2 for w, r in rows) / n
        means.extend((mean, var))
    return m1, m3


def enumerate_samples(p, q, n):
    alphabet = tuple(i for i, a in enumerate(p) if a)
    all_rows = []
    for draw in itertools.product(alphabet, repeat=n):
        mass = math.prod(p[i] for i in draw)
        counts = tuple(draw.count(i) for i in range(len(p)))
        all_rows.append((float(mass), estimators(p, q, counts)))
    return [(math.fsum(w * k[j] for w, k in all_rows),
             math.fsum(w * k[j] ** 2 for w, k in all_rows)
             - math.fsum(w * k[j] for w, k in all_rows) ** 2) for j in range(2)]


def paired_js(p, q):
    valid(p, q)
    m = tuple((a + b) / 2 for a, b in zip(p, q))
    return (exact(p, m) + exact(q, m)) / 2


P, Q = (F(1, 2), F(1, 2)), (F(3, 4), F(1, 4))
ZERO, LEAK = (F(1), F(0)), (F(3, 4), F(1, 4))


def report():
    m = sampling_moments(P, Q, 2)
    u = sampling_moments(ZERO, LEAK, 2)
    r = exact(P, Q)
    def arr(xs):
        return [round(x, 12) for x in xs]
    return dict(old_to_new=round(r, 12), new_to_old=round(exact(Q, P), 12),
                old_both_first=arr(estimators(P, Q, (2, 0))),
                old_both_second=arr(estimators(P, Q, (0, 2))),
                k1_mean_variance=arr(m[0]), k3_mean_variance=arr(m[1]),
                lost_new_mass=arr((u[0][0], u[1][0], u[0][0] - u[1][0])),
                disjoint_js=round(paired_js(ZERO, tuple(reversed(ZERO))), 12),
                deployment_unmeasured=True,
                selected_weight_mean=round(r / 100, 12), rare_max=round(r, 12))


class Checks(unittest.TestCase):
    def test_reference(self):
        self.assertAlmostEqual(exact(P, Q), math.log(4 / 3) / 2)
        self.assertAlmostEqual(exact(Q, P), F(3, 4)*math.log(3 / 2)-F(1, 4)*math.log(2))
        self.assertEqual(exact(P, P), 0)

    def test_samples(self):
        for a, b, n in itertools.product(range(1, 8), range(1, 8), range(1, 5)):
            p, q = (F(a, 8), 1-F(a, 8)), (F(b, 8), 1-F(b, 8))
            for actual, expected in zip(enumerate_samples(p, q, n), sampling_moments(p, q, n)):
                for v, w in zip(actual, expected):
                    self.assertAlmostEqual(v, w, places=12)

    def test_missing_support(self):
        self.assertEqual(exact(LEAK, ZERO), math.inf)
        self.assertAlmostEqual(exact(ZERO, LEAK) - estimators(ZERO, LEAK, (2, 0))[1], .25)
        self.assertEqual(exact(ZERO, ZERO), 0)
        self.assertAlmostEqual(paired_js(ZERO, tuple(reversed(ZERO))), math.log(2))

    def test_bad_samples(self):
        for counts in ((0, 0), (-1, 2), (0, 2), (1, 1), (True, 0)):
            with self.assertRaises(ValueError):
                estimators(ZERO, LEAK, counts)
        with self.assertRaises(ValueError):
            estimators(P, ZERO, (0, 2))

    def test_finite_sign(self):
        self.assertLess(estimators(P, Q, (2, 0))[0], 0)
        self.assertGreater(estimators(P, Q, (2, 0))[1], 0)
        self.assertGreater(estimators(P, Q, (0, 2))[1], estimators(P, Q, (2, 0))[1])

    def test_common_alphabet(self):
        with self.assertRaises(ValueError):
            exact(P, (F(1),))
        with self.assertRaises(ValueError):
            exact(P, (F(-1), F(2)))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), ensure_ascii=False, sort_keys=True))
    else:
        unittest.main()
