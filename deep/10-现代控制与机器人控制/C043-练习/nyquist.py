"""Synthetic contours and independent analytic witnesses. Standard library only."""
import cmath
import math
import sys
import unittest


def q1(s,k):
    return k/(s-1)


def lp8(s,k):
    return k/(s+1)**8


def bp(s,k=math.sqrt(2)):
    return k*s/(s*s+s+1)


def contour(r, n):
    # Counterclockwise boundary of right half disk: imaginary axis downward.
    axis = [1j*r*(1-2*i/n) for i in range(n+1)]
    arc = [r*cmath.exp(1j*math.pi*(i/n-.5)) for i in range(1,n)]
    return axis+arc+[axis[0]]


def poly_winding(path, center=-1):
    path = [p-center for p in path]
    if path[0] != path[-1]:
        raise ValueError("open path")
    steps = []
    for a,b in zip(path,path[1:]):
        if min(abs(a),abs(b)) < 1e-12:
            raise ValueError("critical point reached")
        step = cmath.phase(b/a)
        if abs(step) >= .8*math.pi:
            raise ValueError("ambiguous angular jump")
        steps.append(step)
    return math.fsum(steps)/(2*math.pi)


def witness(loop, r=16, n=8192):
    return poly_winding([loop(s) for s in contour(r,n)])


class Evidence(unittest.TestCase):
    def test_rhp_open_pole_vs_closed_root(self):
        for k in (.5,2):
            analytic_z = int(1-k>0)
            for n in (4096,8192):
                self.assertAlmostEqual(witness(lambda s:q1(s,k),n=n),
                                       analytic_z-1)
        with self.assertRaisesRegex(ValueError, "critical point"):
            witness(lambda s:q1(s,1))

    def test_two_gain_crossings_bandpass(self):
        lo,hi=(math.sqrt(5)-1)/2,(math.sqrt(5)+1)/2
        self.assertAlmostEqual(lo*hi,1)
        self.assertAlmostEqual(cmath.phase(bp(1j*lo)),math.pi/4)
        self.assertAlmostEqual(cmath.phase(bp(1j*hi)),-math.pi/4)
        for w in (lo,hi):
            self.assertAlmostEqual(abs(bp(1j*w)),1)
        # Independent Routh check for s²+(1+sqrt(2))s+1.
        self.assertGreater(1+math.sqrt(2),0)
        self.assertAlmostEqual(witness(bp),0)

    def test_two_negative_crossings_lp8(self):
        gains = [1/math.cos(theta)**8 for theta in (math.pi/8,3*math.pi/8)]
        for theta,k in zip((math.pi/8,3*math.pi/8),gains):
            self.assertAlmostEqual(lp8(1j*math.tan(theta),k),-1)
        for k,z in ((1,0),(4,2),(4096,4)):
            roots=[k**(1/8)*cmath.exp(1j*(2*i+1)*math.pi/8)-1 for i in range(8)]
            self.assertEqual(sum(root.real>0 for root in roots),z)
            self.assertAlmostEqual(witness(lambda s:lp8(s,k)),z)

    def test_orientation_and_invalid_inputs(self):
        path=[cmath.exp(1j*i*math.pi/4) for i in range(8)]+[1]
        self.assertAlmostEqual(poly_winding(path,0),1)
        self.assertAlmostEqual(poly_winding(path[::-1],0),-1)
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            poly_winding([1,-1,1],0)
        with self.assertRaisesRegex(ValueError,"open"):
            poly_winding([1,1j],0)

    def test_sensitivity_distance(self):
        k=2
        for w in (0,.2,1,10):
            v = 1+q1(1j*w,k)
            self.assertAlmostEqual(abs(v),1)
            self.assertAlmostEqual(abs(1/v),1)


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for k in (.5,1,2):
            try:
                print("unstable-open K",k,"P 1; W",round(witness(lambda s:q1(s,k))))
            except ValueError as exc:
                print("unstable-open K",k,"boundary:",exc)
        for theta in (math.pi/8,3*math.pi/8):
            print("eighth order",math.tan(theta),1/math.cos(theta)**8)
        for w in ((math.sqrt(5)-1)/2,(math.sqrt(5)+1)/2):
            print("bandpass",w,math.degrees(cmath.phase(bp(1j*w))))
    else:
        unittest.main()
