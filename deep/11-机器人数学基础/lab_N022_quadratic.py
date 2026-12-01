"""Exact 2-D certificates and synthetic covariance witnesses, no dependencies."""
from fractions import Fraction as F
from math import hypot
import unittest


def mv(a, x):
    return tuple(sum(v*w for v,w in zip(row,x)) for row in a)


def dot(x,y):
    return sum(v*w for v,w in zip(x,y))


def q(a,x):
    return dot(x,mv(a,x))


def transpose(a):
    return tuple(zip(*a))


def prod(a,b):
    return tuple(tuple(dot(row,col) for col in transpose(b)) for row in a)


def classify(a):
    """Exact for int/Fraction symmetric 2x2; do not use for float inputs."""
    if any(not isinstance(x,(int,F)) for row in a for x in row):
        raise TypeError("exact entries required")
    (p,b),(c,d)=a
    if b!=c:
        raise ValueError("symmetric input required")
    det=p*d-b*b
    if p>0 and det>0:
        return "SPD"
    if p>=0 and d>=0 and det>=0:
        return "PSD-singular"
    if det<0:
        return "indefinite"
    return "NSD-singular" if det==0 else "negative definite"


def eigenvalues_display(a):
    (p,b),(_,d)=a
    m=(p+d)/2
    r=hypot((p-d)/2,b)
    return (float(m+r),float(m-r))


def samplecov(points):
    n=len(points)
    if n<2:
        raise ValueError("at least two samples")
    cols=tuple(tuple(map(F,c)) for c in zip(*points))
    centered=[tuple(x-sum(c)/n for x in c) for c in cols]
    return tuple(tuple(dot(c,d)/(n-1) for d in centered) for c in centered)


SPD=((3,1),(1,3))
PSD=((1,2),(2,4))
BAD=((1,2),(2,1))
NARROW=((121,-110),(-110,100))
FULL_POINTS=((-1,0),(1,0),(0,-2),(0,2))
LINE_POINTS=((-1,-2),(0,0),(1,2))


class Tests(unittest.TestCase):
    def test_exact_eigenvectors_and_reconstruction(self):
        u,v=(1,1),(1,-1)
        self.assertEqual(dot(u,v),0)
        self.assertEqual(mv(SPD,u),(4,4))
        self.assertEqual(mv(SPD,v),(2,-2))
        p=tuple(tuple(F(4*u[i]*u[j]+2*v[i]*v[j],2) for j in range(2)) for i in range(2))
        self.assertEqual(p,SPD)
        self.assertEqual(q(SPD,(3,4)),99)

    def test_same_positive_diagonals_are_not_sufficient(self):
        self.assertEqual(classify(SPD),"SPD")
        self.assertEqual(classify(PSD),"PSD-singular")
        self.assertEqual(classify(BAD),"indefinite")
        self.assertEqual(q(PSD,(-2,1)),0)
        self.assertEqual(q(BAD,(1,-1)),-2)
        self.assertEqual(q(BAD,(1,1)),6)

    def test_covariance_exact_from_centered_data(self):
        self.assertEqual(samplecov(FULL_POINTS),((F(2,3),0),(0,F(8,3))))
        self.assertEqual(samplecov(LINE_POINTS),PSD)
        with self.assertRaises(ValueError):
            samplecov(((1,2),))

    def test_congruence_covariance_recalculates_same_results(self):
        h=((2,1),(0,1))
        original=samplecov(FULL_POINTS)
        changed=samplecov(tuple(mv(h,v) for v in FULL_POINTS))
        self.assertEqual(changed,prod(prod(h,original),transpose(h)))
        self.assertEqual(classify(changed),"SPD")
        collapsed=samplecov(tuple(mv(((1,0),(2,0)),v) for v in FULL_POINTS))
        self.assertEqual(classify(collapsed),"PSD-singular")

    def test_finite_grid_misses_exact_zero_direction(self):
        grid=[(x,y) for x in range(-3,4) for y in range(-3,4) if (x,y)!=(0,0)]
        self.assertTrue(all(q(NARROW,v)>0 for v in grid))
        self.assertEqual(q(NARROW,(10,11)),0)
        self.assertEqual(classify(NARROW),"PSD-singular")
        s=F(1,100)
        hidden=((121-s,-110),(-110,100-s))
        self.assertTrue(all(q(hidden,v)>0 for v in grid))
        self.assertEqual(q(hidden,(10,11)),F(-221,100))
        self.assertEqual(classify(hidden),"indefinite")

    def test_impossible_correlation_and_symmetry_gates(self):
        self.assertLess(q(((1,F(6,5)),(F(6,5),1)),(1,-1)),0)
        for a,err in ((((1,2),(3,4)),ValueError),(((1.,0),(0,1)),TypeError)):
            with self.assertRaises(err):
                classify(a)

    def test_signed_other_classes(self):
        self.assertEqual(classify(((-1,0),(0,-1))),"negative definite")
        self.assertEqual(classify(((-1,0),(0,0))),"NSD-singular")
        self.assertEqual(classify(((0,0),(0,0))),"PSD-singular")


if __name__=="__main__":
    for label,a in (("quadratic",SPD),("full sample",samplecov(FULL_POINTS)),
                    ("line sample",samplecov(LINE_POINTS)),("impossible",BAD),
                    ("grid blind", NARROW)):
        print(label,a,classify(a),"eigenvalues(display)",eigenvalues_display(a))
    unittest.main()
