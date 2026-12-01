"""Offline binary64 example; run with python3 -B lab_N019_qr.py."""
from itertools import permutations
from math import hypot
from sys import float_info
import unittest


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def norm(v):
    return hypot(*v)


def subtract(a, c, b):
    return [x-c*y for x, y in zip(a, b)]


def qr(cols, mode, rtol=None):
    if mode not in {"cgs", "mgs", "mgs2"}:
        raise ValueError("unknown mode")
    n = len(cols)
    if not n or any(len(a) != len(cols[0]) for a in cols) or len(cols[0]) < n:
        raise ValueError("expected nonempty tall matrix")
    scale = max(map(norm, cols))
    tol = (max(n, len(cols[0])) * float_info.epsilon if rtol is None else rtol)*scale
    q, r = [], [[0.0]*n for _ in range(n)]
    for j, a in enumerate(cols):
        v = list(a)
        for k in range(2 if mode == "mgs2" else 1):
            for i, u in enumerate(q):
                coef = dot(u, a if mode == "cgs" else v)
                r[i][j] += coef
                v = subtract(v, coef, u)
        r[j][j] = norm(v)
        if r[j][j] <= tol:
            raise ArithmeticError(f"numerical rank gate at column {j}")
        q.append([x/r[j][j] for x in v])
    return q, r


def metrics(a, q, r):
    orth = norm([dot(u, v) - (i == j)
                 for i, u in enumerate(q) for j, v in enumerate(q)])
    predicted = [[sum(q[i][k]*r[i][j] for i in range(len(q)))
                  for k in range(len(a[0]))] for j in range(len(a))]
    relative = norm([x-y for c, d in zip(a, predicted) for x, y in zip(c, d)])
    relative /= norm([x for c in a for x in c])
    return orth, relative


def witness(e):
    return [[1., e, 0., 0.], [1., 0., e, 0.], [1., 0., 0., e]]


class Tests(unittest.TestCase):
    def test_known_qr_and_sign(self):
        a = [[3., 4., 0.], [4., 3., 0.]]
        q, r = qr(a, "mgs")
        for got, expected in zip([r[0][0], r[0][1], r[1][1], *q[1]],
                                 [5., 4.8, 1.4, .8, -.6, 0.]):
            self.assertAlmostEqual(got, expected)
        self.assertLess(max(metrics(a, q, r)), 1e-14)

    def test_near_dependence_detected_by_independent_metric(self):
        a = witness(1e-8)
        c, m, mm = [metrics(a, *qr(a, mode)) for mode in ("cgs", "mgs", "mgs2")]
        self.assertGreater(c[0], 0.1)
        self.assertLess(m[0], 5e-8)
        self.assertLess(mm[0], 1e-14)
        self.assertTrue(all(row[1] < 1e-14 for row in (c, m, mm)))

    def test_exact_dependence_gate(self):
        a = [[1., 2., 3.], [2., 4., 6.]]
        for mode in ("cgs", "mgs", "mgs2"):
            with self.assertRaises(ArithmeticError):
                qr(a, mode)

    def test_permuted_columns_reconstruction_requires_permutation(self):
        a = [[3., 4., 0.], [4., 3., 0.], [0., 0., 1.]]
        for p in permutations(range(3)):
            ordered = [a[i] for i in p]
            q, r = qr(ordered, "mgs")
            self.assertLess(metrics(ordered, q, r)[1], 1e-14)
            if p != (0, 1, 2):
                self.assertGreater(metrics(a, q, r)[1], 0.1)

    def test_scaled_input_still_uses_relative_gate(self):
        for s in (1e-80, 1e80):
            a = [[s*x for x in v] for v in witness(1e-8)]
            q, r = qr(a, "mgs2")
            self.assertLess(max(metrics(a, q, r)), 1e-14)
            with self.assertRaises(ArithmeticError):
                qr(a, "mgs2", rtol=1e-6)

    def test_invalid_shapes(self):
        with self.assertRaises(ValueError):
            qr([[1., 2.], [3.]], "mgs")


if __name__ == "__main__":
    for e in (1e-2, 1e-4, 1e-6, 1e-8, 1e-10, 1e-12):
        a = witness(e)
        for mode in ("cgs", "mgs", "mgs2"):
            q, r = qr(a, mode)
            print(f"eps={e:.0e} {mode:4s} orth={metrics(a,q,r)[0]:.3e} "
                  f"recon={metrics(a,q,r)[1]:.3e} r33={r[-1][-1]:.3e}")
    unittest.main()
