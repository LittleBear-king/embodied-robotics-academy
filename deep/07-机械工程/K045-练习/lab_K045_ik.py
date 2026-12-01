"""Pure geometry. Not device angles or ranges."""
from math import atan2,cos,pi,sin,sqrt,dist,isfinite
import unittest


def solve(x,y,l1=2.,l2=1.):
    if not all(map(isfinite,(x,y,l1,l2))) or min(l1,l2)<=0:
        raise ValueError("invalid input")
    d2=x*x+y*y
    if d2 == 0 and l1==l2:
        return "family", ()
    k=(d2-l1*l1-l2*l2)/(2*l1*l2)
    if k < -1 or k > 1:
        return "unreachable", ()
    h=sqrt(max(0,1-k*k))
    roots=[]
    for s in ((h,-h) if h else (0,)):
        b=atan2(s,k)
        a=atan2(y,x)-atan2(l2*s,l1+l2*k)
        roots.append((a,b))
    return ("two" if h else "boundary"),tuple(roots)


def fk(a,b,l1=2,l2=1):
    return l1*cos(a)+l2*cos(a+b), l1*sin(a)+l2*sin(a+b)


class Checks(unittest.TestCase):
    def test_two_and_verification(self):
        state,roots=solve(2,1)
        self.assertEqual(state,"two")
        self.assertAlmostEqual(roots[0][0],0)
        self.assertAlmostEqual(roots[0][1],pi/2)
        self.assertAlmostEqual(roots[1][0],2*atan2(1,2))
        self.assertAlmostEqual(roots[1][1],-pi/2)
        for a,b in roots:
            self.assertLess(dist(fk(a,b),(2,1)),1e-12)

    def test_bounds(self):
        for x, angle in ((3,0),(1,pi)):
            k,r=solve(x,0)
            self.assertEqual(k,"boundary")
            self.assertEqual(len(r),1)
            self.assertAlmostEqual(r[0][1],angle)
            self.assertLess(dist(fk(*r[0]),(x,0)),1e-12)

    def test_strict_no_clamp(self):
        for x,y in ((3.01,0),(.9,0),(0,0)):
            self.assertEqual(solve(x,y),("unreachable",()))

    def test_equal_link_origin_family(self):
        self.assertEqual(solve(0,0,2,2),("family",()))
        for a in (0,.7,1.4):
            self.assertLess(dist(fk(a,pi,2,2),(0,0)),1e-12)

    def test_fixed_theta_mirror(self):
        a,b=solve(2,1)[1][0]
        self.assertLess(dist(fk(-a,-b),(2,-1)),1e-12)

    def test_branch_angles_are_not_joint_limits(self):
        root=solve(2,1)[1]
        self.assertGreater(root[0][1],0)
        self.assertLess(root[1][1],0)


if __name__=="__main__":
    unittest.main(verbosity=2)
