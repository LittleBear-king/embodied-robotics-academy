"""Synthetic planar bars; no CAD dependency, actuator, or device access."""
import cmath
import math
import sys
import unittest


def cross(u, v):
    return (u.conjugate()*v).imag


def proper_intersect(a, b, c, d, tol=1e-12):
    # Endpoint/touch deliberately excluded; generic poses only.
    def side(p, q, r):
        x = cross(q-p, r-p)
        return (x > tol)-(x < -tol)
    return side(a,b,c)*side(a,b,d)==-1 and side(c,d,a)*side(c,d,b)==-1


def classify(a,b,c,d):
    return proper_intersect(a,b,c,d) or proper_intersect(b,c,d,a)


def solve(b, d, p, q, eps=1e-12):
    """p=|BC|, q=|DC|. Return status and (orientation,C) pairs."""
    if min(p,q)<=0:
        raise ValueError("positive radii needed")
    v=d-b
    r=abs(v)
    if r<=eps:
        return ("coincident" if abs(p-q)<=eps else "none"), []
    if r>p+q+eps or r<abs(p-q)-eps:
        return "none", []
    along=(r*r+p*p-q*q)/(2*r)
    u=v/r
    foot=b+along*u
    if min(abs(r-p-q),abs(r-abs(p-q)))<=eps:
        return "tangent", [(0,foot)]
    h=math.sqrt(max(0,(p-along)*(p+along)))
    return "two", [(i, foot+i*1j*u*h) for i in (1,-1)]


def oracle_from_rocker(b,d,p,q):
    # Solve a law-of-cosines angle at D, not B-centred foot/height.
    r=abs(b-d)
    axis=cmath.phase(b-d)
    delta=math.acos((r*r+q*q-p*p)/(2*r*q))
    return [d+q*cmath.exp(1j*(axis+i*delta)) for i in (1,-1)]


def example(deg):
    return 0j, 2*cmath.exp(1j*math.radians(deg)), 5+0j


class Geometry(unittest.TestCase):
    def test_three_intended_input_angles(self):
        for deg in (30,60,90):
            with self.subTest(deg=deg):
                a,b,d=example(deg)
                status,pairs=solve(b,d,3,3)
                self.assertEqual(status,"two")
                oracle=oracle_from_rocker(b,d,3,3)
                for orient,c in pairs:
                    self.assertAlmostEqual(abs(c-b),3)
                    self.assertAlmostEqual(abs(c-d),3)
                    self.assertEqual(math.copysign(1,cross(d-b,c-b)),orient)
                    self.assertLess(min(abs(c-y) for y in oracle),1e-12)
                    self.assertEqual(classify(a,b,c,d),orient==-1)

    def test_exact_sixty(self):
        _,b,d=example(60)
        _,pairs=solve(b,d,3,3)
        midpoint=3+math.sqrt(3)*.5j
        delta=complex(math.sqrt(3),4)*math.sqrt(17/19)/2
        for (orient,c) in pairs:
            self.assertAlmostEqual(c,midpoint+orient*delta)

    def test_outer_inner_and_coincident(self):
        a,b,d=example(120)
        self.assertEqual(solve(b,d,3,3),("none",[]))
        self.assertEqual(solve(0j,6+0j,3,3),("tangent",[(0,3+0j)]))
        self.assertEqual(solve(0j,2+0j,5,3),("tangent",[(0,5+0j)]))
        self.assertEqual(solve(0j,1+0j,5,3),("none",[]))
        self.assertEqual(solve(0j,0j,3,3),("coincident",[]))
        self.assertEqual(solve(0j,0j,3,4),("none",[]))

    def test_unequal_generic_and_swapped_radii(self):
        b,d=0j,4+0j
        expected=[4+3j,4-3j]
        for p,q,truth in ((5,3,expected),(3,5,[3j,-3j])):
            status,pairs=solve(b,d,p,q)
            self.assertEqual(status,"two")
            self.assertEqual([c for _,c in pairs],truth)
            check=oracle_from_rocker(b,d,p,q)
            self.assertTrue(all(min(abs(x-y) for y in check)<1e-12 for x in truth))

    def test_mirror_reverses_orientation_not_crossing(self):
        a,b,d=example(60)
        direct=dict(solve(b,d,3,3)[1])
        mirror=dict(solve(b.conjugate(),d,3,3)[1])
        for i,c in direct.items():
            self.assertAlmostEqual(mirror[-i],c.conjugate())
            self.assertEqual(classify(a,b,c,d),
                             classify(a,b.conjugate(),mirror[-i],d))

    def test_approach_to_feasibility_boundary(self):
        limit=math.degrees(math.acos(-7/20))
        above=[]
        for delta in (1,.01,.0001):
            _,b,d=example(limit-delta)
            _,pairs=solve(b,d,3,3)
            above.append(abs(pairs[0][1]-pairs[1][1]))
        self.assertGreater(above[0],above[1])
        self.assertGreater(above[1],above[2])
        _,b,d=example(limit+.0001)
        self.assertEqual(solve(b,d,3,3)[0],"none")


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for deg in (30,60,90,120):
            a,b,d=example(deg)
            status,pairs=solve(b,d,3,3)
            print(deg,status,[(i,round(c.real,6),round(c.imag,6),
                              classify(a,b,c,d)) for i,c in pairs])
    else:
        unittest.main()
