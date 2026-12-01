"""Three synthetic offline ordinary least-squares cases; standard library only."""
from fractions import Fraction as F
from math import hypot, copysign
from sys import float_info
import unittest


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def solve_triangular(t, z):
    x = [0.]*len(z)
    for i in reversed(range(len(z))):
        x[i] = (z[i]-dot(t[i][i+1:], x[i+1:]))/t[i][i]
    return x


def householder(a, b):
    m, n = len(a), len(a[0])
    t, z = [list(map(float, row)) for row in a], list(map(float, b))
    scale = max(hypot(*c) for c in zip(*t))
    gate = max(m, n)*float_info.epsilon*scale
    for k in range(n):
        v = [t[i][k] for i in range(k, m)]
        length = hypot(*v)
        if length <= gate:
            raise ArithmeticError(f"QR numerical-rank gate at column {k+1}")
        v[0] += copysign(length, v[0])
        s = hypot(*v)
        v = [x/s for x in v]
        for j in range(k+1, n):
            d = 2*dot(v, [t[i][j] for i in range(k, m)])
            for i in range(k, m):
                t[i][j] -= d*v[i-k]
        d = 2*dot(v, z[k:])
        for i in range(k, m):
            z[i] -= d*v[i-k]
        t[k][k] = -copysign(length, v[0])
        for i in range(k+1, m):
            t[i][k] = 0.0
    return solve_triangular(t[:n], z[:n]), hypot(*z[n:])


def gram(a, b):
    cols = list(zip(*a))
    return [[dot(c, d) for d in cols] for c in cols], [dot(c, b) for c in cols]


def normal_two(a, b, *, exact=False):
    convert = F if exact else float
    g, h = gram([[convert(x) for x in row] for row in a], [convert(x) for x in b])
    d = g[0][0]*g[1][1]-g[0][1]*g[1][0]
    if d <= 0:
        raise ArithmeticError("Gram determinant nonpositive; do not infer rank of A")
    return [(g[1][1]*h[0]-g[0][1]*h[1])/d, (g[0][0]*h[1]-g[1][0]*h[0])/d]


def residual(a, b, x):
    return [bi-dot(row, x) for row, bi in zip(a, b)]


def near(e=F(1,10**8)):
    # a2 = a1 + e*w; w is orthogonal to a1 and to the unmodeled event r.
    c, w, r = [1]*4, [1,-1,1,-1], [F(1,1000),F(1,1000),F(-1,1000),F(-1,1000)]
    a = [[ci, ci+e*wi] for ci, wi in zip(c,w)]
    b = [3*ci+2*e*wi+ri for ci,wi,ri in zip(c,w,r)]
    return a,b


BASE = ([[1,-1],[1,0],[1,1]],[1,2,5])
RANK = ([[1,2]]*4,[2,4,2,4])


class Tests(unittest.TestCase):
    def test_hand_affine(self):
        a,b = BASE
        x,tail = householder(a,b)
        self.assertEqual(normal_two(a,b,exact=True),[F(8,3),F(2)])
        self.assertLess(hypot(x[0]-8/3,x[1]-2), 1e-14)
        self.assertAlmostEqual(tail, (2/3)**.5)
        self.assertTrue(all(abs(dot(c,residual(a,b,x))) < 1e-14 for c in zip(*a)))

    def test_near_weak_direction_gram_failure(self):
        a,b = near()
        x,tail = householder(a,b)
        self.assertEqual(normal_two(a,b,exact=True),[1,2])
        self.assertLess(hypot(x[0]-1,x[1]-2), 5e-3)
        self.assertAlmostEqual(tail, .002)
        with self.assertRaises(ArithmeticError):
            normal_two(a,b)

    def test_moderate_epsilon_two_paths(self):
        a,b = near(F(1,10**3))
        x,_ = householder(a,b)
        xn = normal_two(a,b)
        self.assertLess(hypot(*(u-v for u,v in zip(x,xn))),1e-8)

    def test_identical_span_rank_deficient(self):
        a,b = RANK
        for f in (householder,normal_two):
            with self.assertRaises(ArithmeticError):
                f(a,b)
        x = [F(3,5),F(6,5)]
        self.assertEqual(residual(a,b,x),[-1,1,-1,1])
        self.assertTrue(all(dot(c,residual(a,b,x)) == 0 for c in zip(*a)))
        self.assertEqual(residual(a,b,[3,0]),residual(a,b,[1,1]))

    def test_small_prediction_change_can_hide_parameter_error(self):
        a,b = near()
        base = residual(a,b,[1,2])
        wrong = residual(a,b,[-99,102])
        self.assertLess(hypot(*(float(u-v) for u,v in zip(base,wrong))), 3e-6)
        self.assertGreater(hypot(-100,100),140)

    def test_permuted_rows_do_not_change_exact_result(self):
        for a,b in (BASE,near()):
            self.assertEqual(normal_two(a,b,exact=True),normal_two(a[::-1],b[::-1],exact=True))


if __name__ == "__main__":
    for name,(a,b) in (("affine",BASE),("near",near()),("rank",RANK)):
        print(name)
        for key,f in (("QR",lambda a,b: householder(a,b)[0]),
                      ("normal float",normal_two),
                      ("normal exact oracle",lambda a,b: normal_two(a,b,exact=True))):
            try:
                x = f(a,b)
                r = residual(a,b,x)
                print(key, f"x={x}", f"norm={hypot(*r):.9g}",
                      f"stationarity={hypot(*(dot(c,r) for c in zip(*a))):.3g}")
            except ArithmeticError as exc:
                print(key, "WARN", exc)
    unittest.main()
