"""Exact synthetic monotone root and directed bounds. Standard library only."""
from fractions import Fraction as Q
import unittest


L,R=Q(1,2),Q(3,2)
MLO,MHI=Q(3),Q(5)


def f(x):
    x=Q(x)
    if not L<=x<=R:
        raise ValueError("outside model domain")
    return x*x+2*x-4


def bisect(fun,a,b,n):
    if a>b or n<0:
        raise ValueError("invalid interval or step count")
    va,vb=fun(a),fun(b)
    if va==0:
        return a,a
    if vb==0:
        return b,b
    if not va<0<vb:
        raise ValueError("need signed increasing-oriented bracket")
    for _ in range(n):
        c=(a+b)/2
        vc=fun(c)
        if vc==0:
            return c,c
        if vc<0:
            a=c
        else:
            b=c
    return a,b


def certified_sign(value,error):
    if error<0:
        raise ValueError("negative uncertainty")
    if value-error>0:
        return 1
    if value+error<0:
        return -1
    return 0  # unresolved, not a proof of exact zero


def root_interval_from_positive_residual(x,rmin,rmax,m,M):
    if not (0<rmin<=rmax and 0<m<=M):
        raise ValueError("nonzero positive residual and positive slope bound required")
    return x-rmax/m,x-rmin/M


class Lab(unittest.TestCase):
    def test_calibration_sign_and_monotone_bound(self):
        self.assertEqual((f(L),f(R)),(Q(-11,4),Q(5,4)))
        for a,b in ((L,R),(Q(7,8),Q(9,8)),(Q(5,4),R)):
            self.assertEqual((f(b)-f(a))/(b-a),a+b+2)
            self.assertTrue(MLO<=a+b+2<=MHI)

    def test_bisection_against_separate_squared_root_witness(self):
        a,b=bisect(f,L,R,20)
        self.assertEqual(b-a,Q(1,2**20))
        self.assertLessEqual((a+1)**2,5)
        self.assertGreaterEqual((b+1)**2,5)
        self.assertLessEqual(a,Q(123607,100000))
        self.assertGreaterEqual(b,Q(123606,100000))
        self.assertEqual((a+b)/2-a,Q(1,2**21))

    def test_directional_bracket_residual_and_intersection(self):
        x=Q(5,4)
        r=f(x)
        self.assertEqual(r,Q(1,16))
        out=root_interval_from_positive_residual(x,r,r,MLO,MHI)
        self.assertEqual(out,(Q(59,48),Q(99,80)))
        widened=root_interval_from_positive_residual(x,r-Q(1,100),r+Q(1,100),MLO,MHI)
        self.assertEqual(widened,(Q(1471,1200),Q(2479,2000)))
        self.assertLessEqual((widened[0]+1)**2,5)
        self.assertGreaterEqual((widened[1]+1)**2,5)
        self.assertEqual(certified_sign(Q(1,100),Q(1,50)),0)
        with self.assertRaises(ValueError):
            root_interval_from_positive_residual(x,0,r,MLO,MHI)

    def test_jump_tangent_and_multiple_roots_are_distinct(self):
        j=lambda x: -1 if x<1 else 1
        self.assertLess(j(L),0)
        self.assertGreater(j(R),0)
        self.assertTrue(all(j(Q(i,32)) in (-1,1) for i in range(16,49)))
        t=lambda x:(x-1)**2
        self.assertGreater(t(L)*t(R),0)
        self.assertEqual(t(1),0)
        p=lambda x:(x-1)*(x-2)*(x-3)
        self.assertLess(p(0)*p(4),0)
        self.assertEqual([p(k) for k in (1,2,3)],[0,0,0])

    def test_domain_endpoint_and_no_bracket(self):
        with self.assertRaisesRegex(ValueError,"domain"):
            f(Q(1,4))
        with self.assertRaisesRegex(ValueError,"bracket"):
            bisect(f,L,Q(1),8)
        self.assertEqual(bisect(lambda x:x-L,L,R,8),(L,L))

    def test_slope_zero_unique_but_residual_estimate_no_uniform_m(self):
        for h in (Q(1,10),Q(1,100),Q(1,1000)):
            self.assertLess(h**3,h)
            self.assertEqual((h**3)/h,h*h)
        with self.assertRaises(ValueError):
            root_interval_from_positive_residual(Q(1,10),Q(1,1000),Q(1,1000),0,3)


if __name__=="__main__":
    print("synthetic bracket", (L,R),"endpoint residual", (f(L),f(R)),
          "20 bisections", bisect(f,L,R,20),
          "directed residual bracket",root_interval_from_positive_residual(Q(5,4),Q(1,16),Q(1,16),MLO,MHI),flush=True)
    unittest.main(verbosity=2)
