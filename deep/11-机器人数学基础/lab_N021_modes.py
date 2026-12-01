"""Small synthetic discrete systems only. Rows of A use the x[k+1]=A x[k] convention."""
from cmath import sqrt
from fractions import Fraction as F
from math import hypot, atan2, pi
import unittest


def spectrum2(a):
    (p, q), (r, s) = a
    t, d = p+s, p*s-q*r
    root = sqrt(t*t-4*d)
    return (t+root)/2, (t-root)/2


def apply(a, x):
    return tuple(sum(ai*xi for ai, xi in zip(row, x)) for row in a)


def evolve(a, x, n):
    for _ in range(n):
        x = apply(a, x)
    return x


def mul(a,b):
    return tuple(tuple(sum(u*v for u,v in zip(row,c)) for c in zip(*b)) for row in a)


def norm(x):
    return hypot(*(abs(i) for i in x))


ROT = ((F(3,5),F(-4,5)),(F(4,5),F(3,5)))
DECAY_ROT = tuple(tuple(F(4,5)*v for v in row) for row in ROT)
SHEAR = ((F(4,5),F(6,5)),(F(0),F(4,5)))
CONTROL = ((F(4,5),F(0)),(F(0),F(4,5)))


class Tests(unittest.TestCase):
    def test_two_real_distinct_modes(self):
        a = ((F(1,2),F(1,4)),(0,F(-1,2)))
        self.assertEqual(spectrum2(a),(.5+0j,-.5+0j))
        self.assertEqual(apply(a,(1,0)),(F(1,2),0))
        self.assertEqual(apply(a,(-1,4)),(F(1,2),-2))

    def test_exact_complex_mode_and_real_norm_decay(self):
        lam = complex(F(12,25),F(16,25))
        self.assertLess(abs(spectrum2(DECAY_ROT)[0]-lam),1e-15)
        v = (1,-1j)
        self.assertLess(norm(tuple(x-lam*y for x,y in zip(apply(DECAY_ROT,v),v))),1e-15)
        for k in range(12):
            self.assertAlmostEqual(norm(evolve(DECAY_ROT,(3,4),k)),5*.8**k)
        x,y = apply(ROT,(1,0))
        self.assertAlmostEqual(atan2(y,x)*180/pi,53.13010235415598)

    def test_nonnormal_exact_jordan_transient(self):
        self.assertEqual(spectrum2(SHEAR),spectrum2(CONTROL))
        for k in range(1,30):
            self.assertEqual(evolve(SHEAR,(0,1),k),(F(6,5)*k*F(4,5)**(k-1),F(4,5)**k))
        trace = [norm(evolve(SHEAR,(0,1),k)) for k in range(61)]
        self.assertEqual(max(range(len(trace)),key=trace.__getitem__),4)
        self.assertGreater(trace[4],2.4)
        self.assertLess(trace[-1],.001)

    def test_unit_modulus_needs_more_than_radius(self):
        a = ((1,1),(0,1))
        self.assertEqual(spectrum2(a),(1+0j,1+0j))
        self.assertEqual(evolve(a,(0,1),50),(50,1))
        self.assertAlmostEqual(norm(evolve(ROT,(3,4),50)),5.)

    def test_scale_changes_display_norm_not_eigenvalues(self):
        # x=S z; A_z = S^-1 A_x S, with S=diag(2,1).
        s,si = ((2,0),(0,1)), ((F(1,2),0),(0,1))
        az = mul(mul(si,SHEAR),s)
        self.assertEqual(spectrum2(az),spectrum2(SHEAR))
        x = evolve(SHEAR,(0,1),4)
        z = evolve(az,(0,1),4)
        self.assertEqual(apply(s,z),x)
        self.assertNotAlmostEqual(norm(z),norm(x))

    def test_one_step_gain_is_not_spectral_radius(self):
        e2 = (0,1)
        self.assertAlmostEqual(max(abs(e) for e in spectrum2(SHEAR)),.8)
        self.assertGreater(norm(apply(SHEAR,e2)),1.4)


if __name__ == "__main__":
    for name,a in (("rotation-decay",DECAY_ROT),("normal",CONTROL),("nonnormal",SHEAR)):
        print(name, spectrum2(a))
        for k in (0,1,2,3,4,5,10,20,60):
            x=evolve(a,(0,1),k)
            print(k, *(f"{float(v):.6g}" for v in x),f"norm={norm(x):.9g}")
    unittest.main()
