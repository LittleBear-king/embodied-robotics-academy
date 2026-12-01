"""Exact directional witnesses for conditioning. Synthetic/offline only."""
from fractions import Fraction as F
from math import sqrt, hypot
import unittest

A=(F(1),F(1,1000))
X=(F(1),F(0))
DELTA=F(1,1000)


def mul(diag,x):
    return tuple(s*u for s,u in zip(diag,x))


def div(diag,b):
    return tuple(t/s for s,t in zip(diag,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def norm(x):
    return hypot(*x)


def diagcond(diag):
    u=tuple(map(abs,diag))
    if not min(u):
        raise ValueError("singular")
    return max(u)/min(u)


def rhs_bound(a,x,r):
    b=mul(a,x)
    if not norm(x) or not norm(b):
        raise ValueError("relative error undefined")
    return float(diagcond(a))*norm(r)/norm(b)


def model_bound(kappa, da, db):
    if kappa*da>=1:
        raise ValueError("sufficient bound unavailable when kappa*da >= 1")
    return kappa*(da+db)/(1-kappa*da)


def quantize(value,step):
    if step<=0:
        raise ValueError("step must be positive")
    return step*round(value/step)  # exact rational, ties to even, no clipping


class Tests(unittest.TestCase):
    def test_equal_residuals_different_errors(self):
        b=mul(A,X)
        e1,e2=(DELTA,0),(0,1)
        x1=(X[0]+e1[0],X[1]+e1[1])
        x2=(X[0]+e2[0],X[1]+e2[1])
        r1,r2=sub(b,mul(A,x1)),sub(b,mul(A,x2))
        self.assertEqual(norm(r1),norm(r2))
        self.assertEqual(norm(e2)/norm(e1),1000)
        self.assertAlmostEqual(rhs_bound(A,X,r2),norm(e2))

    def test_rhs_bound_is_not_error_estimate(self):
        r=(DELTA,0)
        self.assertAlmostEqual(rhs_bound(A,X,r),1)
        self.assertAlmostEqual(norm(div(A,r)),.001)
        self.assertEqual(diagcond((1,1)),1)

    def test_combined_bound_exact_directional_example(self):
        a=(F(1),F(1,100))
        x=(F(0),F(1))
        da,db=F(1,1000),F(1,100)
        changed=(a[0],a[1]-da)
        b=mul(a,x)
        bnew=(b[0],b[1]*(1+db))
        e=sub(div(changed,bnew),x)
        self.assertEqual(e[1],F(11,90))
        self.assertGreater(model_bound(diagcond(a),da,db),e[1])
        with self.assertRaises(ValueError):
            model_bound(diagcond(a),F(1,100),0)

    def test_bound_unavailable_does_not_mean_actual_singular(self):
        # delta norm reaches the sufficient-condition threshold in a fast axis.
        a=(F(1),F(1,100))
        changed=(F(101,100),a[1])
        self.assertEqual(div(changed,mul(changed,(2,3))),(2,3))
        with self.assertRaises(ValueError):
            model_bound(diagcond(a),F(1,100),0)

    def test_quantization_bounds_and_amplification(self):
        steps=(F(1,1000),F(1,500))
        b=(F(1,2000),F(1,1000))
        z=tuple(quantize(t,s) for t,s in zip(b,steps))
        e=sub(z,b)
        self.assertEqual(tuple(abs(t) for t in e),tuple(s/2 for s in steps))
        self.assertAlmostEqual(norm(e),sqrt(sum((float(s)/2)**2 for s in steps)))
        self.assertEqual(norm(div(A,e)),hypot(.0005,1))
        with self.assertRaises(ValueError):
            quantize(1,0)

    def test_relative_zero_and_coordinate_contract(self):
        with self.assertRaises(ValueError):
            rhs_bound(A,(0,0),(0,1))
        # x = S z, S = diag(1,1000). New A_z = A S has cond 1.
        z=(0,F(1,1000)); s=(1,1000)
        self.assertEqual(diagcond(mul(A,s)),1)
        self.assertEqual(mul(A,mul(s,z)),mul(mul(A,s),z))
        self.assertNotEqual(norm(z),norm(mul(s,z)))


if __name__=="__main__":
    for label,xhat in (("fast",(1+DELTA,0)),("weak",(1,1))):
        r=sub(mul(A,X),mul(A,xhat))
        print(label, f"residual={norm(r):g}", f"parameter error={norm(sub(xhat,X)):g}",
              f"worst relative bound={rhs_bound(A,X,r):g}")
    print("condition number",diagcond(A))
    unittest.main()
