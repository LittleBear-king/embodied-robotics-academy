"""Synthetic dimensionless Euler-Bernoulli FE, no external packages."""
from math import isfinite
from fractions import Fraction
import unittest


def solve(a, b):
    # pivoted Gaussian elimination of a small reduced dense teaching system.
    n = len(b)
    M = [list(row)+[rhs] for row,rhs in zip(a,b)]
    for i in range(n):
        j = max(range(i,n),key=lambda k:abs(M[k][i]))
        if abs(M[j][i]) < 1e-8:
            raise ValueError("unsupported singular or near-singular teaching system")
        M[i],M[j]=M[j],M[i]
        for k in range(i+1,n):
            factor=M[k][i]/M[i][i]
            for p in range(i+1,n+1):
                M[k][p]-=factor*M[i][p]
            M[k][i]=0.
    x=[0.]*n
    for i in range(n-1,-1,-1):
        x[i]=(M[i][-1]-sum(M[i][j]*x[j] for j in range(i+1,n)))/M[i][i]
    return x


def beam(n, root="clamped", load="uniform"):
    if type(n) is not int or not 1 <= n <= 16 or root not in {"clamped","pin_free"} or load not in {"uniform","point"}:
        raise ValueError("unsupported paper selection")
    h=1/n
    size=2*(n+1)
    K=[[0.]*size for _ in range(size)]
    F=[0.]*size
    D=((12,6*h,-12,6*h), (6*h,4*h*h,-6*h,2*h*h),
       (-12,-6*h,12,-6*h), (6*h,2*h*h,-6*h,4*h*h))
    Q=(h/2,h*h/12,h/2,-h*h/12) if load=="uniform" else (0,0,0,0)
    for e in range(n):
        for i in range(4):
            F[2*e+i]+=Q[i]
            for j in range(4):
                K[2*e+i][2*e+j]+=D[i][j]/h**3
    if load=="point":
        F[-2]=1.
    scales=2 if root=="clamped" else 1
    u=[0.]*scales+solve([row[scales:] for row in K[scales:]],F[scales:])
    R=[sum(a*b for a,b in zip(row,u))-f for row,f in zip(K,F)]
    return u,R, sum(a*b for a,b in zip(F,u))/2


def value(u, x):
    if not isfinite(x) or not 0<=x<=1:
        raise ValueError("dimensionless position outside beam")
    n=len(u)//2-1
    e=min(int(n*x),n-1)
    s=n*x-e
    shape=(1-3*s*s+2*s**3, (s-2*s*s+s**3)/n,
           3*s*s-2*s**3, (-s*s+s**3)/n)
    return sum(a*b for a,b in zip(shape,u[2*e:2*e+4]))


def exact(x):
    return x*x*(6-4*x+x*x)/24


class Checks(unittest.TestCase):
    def test_nodal_and_reaction_consistency(self):
        for n in (2,4,8):
            u,R,W=beam(n)
            for i in range(n+1):
                self.assertAlmostEqual(value(u,i/n),exact(i/n),places=10)
            self.assertAlmostEqual(R[0],-1,places=10)
            self.assertAlmostEqual(R[1],-.5,places=10)
            self.assertLess(max(abs(r) for r in R[2:]),1e-10)
            self.assertAlmostEqual(u[-1],1/6)

    def test_independent_Hermite_quartic_error(self):
        x=Fraction(37,100)
        for n in (2,4,8):
            a=Fraction(int(n*x),n)
            b=a+Fraction(1,n)
            u,_,_=beam(n)
            self.assertAlmostEqual(exact(float(x))-value(u,float(x)),
                                   float((x-a)**2*(x-b)**2/24),places=11)

    def test_nonnodal_convergence_and_energy(self):
        errors=[]
        gaps=[]
        for n in (2,4,8):
            u,_,W=beam(n)
            errors.append(exact(.37)-value(u,.37))
            gaps.append(1/40-W)
        self.assertTrue(0<errors[2]<errors[1]<errors[0])
        self.assertTrue(0<gaps[2]<gaps[1]<gaps[0])
        self.assertAlmostEqual(gaps[0]/gaps[1],16,places=6)

    def test_wrong_support_and_load_are_separate(self):
        with self.assertRaisesRegex(ValueError,"singular"):
            beam(4,root="pin_free")
        u,R,_=beam(4,load="point")
        self.assertAlmostEqual(u[-2],1/3)
        self.assertAlmostEqual(R[0],-1)
        self.assertAlmostEqual(R[1],-1)
        self.assertNotAlmostEqual(u[-2],exact(1))

    def test_scope(self):
        for k in (0,17,True,1.2):
            with self.assertRaises(ValueError):
                beam(k)
        with self.assertRaises(ValueError):
            value(beam(2)[0],1.01)


if __name__ == "__main__":
    for n in (2,4,8):
        u,R,W=beam(n)
        print(n,"v(.37)",f"{value(u,.37):.12f}","error",
              f"{exact(.37)-value(u,.37):.12g}","tip",f"{u[-2]:.12f}",
              "U",f"{W:.12f}","root reaction",tuple(round(x,10) for x in R[:2]))
    unittest.main(verbosity=2)
