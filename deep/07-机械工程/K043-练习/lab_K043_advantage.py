"""Pure paper four-bar geometry, with no device or load interface."""
import math
import unittest

TOGGLE = math.acos(-5/16)


def pose(t, branch=1):
    if branch not in (-1, 1):
        raise ValueError("unknown branch")
    b = 2*math.cos(t), 2*math.sin(t)
    x,y = 4-b[0], -b[1]
    d = math.hypot(x,y)
    if d > 5+1e-12 or d < 1-1e-12:
        raise ValueError("no intersection")
    a = (d*d+5)/(2*d)
    h = math.sqrt(max(0,9-a*a))
    c = b[0]+(a*x-branch*h*y)/d, b[1]+(a*y+branch*h*x)/d
    return b,c


def metrics(t, branch=1):
    b,c = pose(t,branch)
    rod = c[0]-b[0],c[1]-b[1]
    ki = b[0]*rod[1]-b[1]*rod[0]
    ko = (c[0]-4)*rod[1]-c[1]*rod[0]
    return abs(ko)/6, None if abs(ko)<1e-9 else ki/ko, None if abs(ki)<1e-9 else ko/ki


class Checks(unittest.TestCase):
    def test_closes_and_scan(self):
        for deg in (20,70,100,107):
            for branch in (-1,1):
                b,c = pose(math.radians(deg),branch)
                self.assertAlmostEqual(math.dist(b,(0,0)),2)
                self.assertAlmostEqual(math.dist(b,c),3)
                self.assertAlmostEqual(math.dist(c,(4,0)),2)
        angles = [metrics(math.radians(x))[0] for x in (70,100,107)]
        self.assertGreater(angles[0],angles[1])
        self.assertGreater(angles[1],angles[2])

    def test_velocity_finite_difference(self):
        for deg in (20,70,100,107):
            t = math.radians(deg)
            def angle(tick):
                _, p = pose(tick)
                return math.atan2(p[1], p[0]-4)
            h=1e-6
            a,b=angle(t-h), angle(t+h)
            delta=math.atan2(math.sin(b-a),math.cos(b-a))
            self.assertAlmostEqual(delta/(2*h),metrics(t)[1],places=6)

    def test_power_and_sign(self):
        ratios = []
        for t in map(math.radians,(20,70,100,107)):
            _,omega,torque=metrics(t)
            self.assertAlmostEqual(omega*torque,1)
            ratios.append(torque)
        self.assertGreater(ratios[-2],ratios[-1])
        self.assertLess(metrics(math.radians(70),-1)[1],0)

    def test_dead_endpoint_and_unreachable(self):
        self.assertAlmostEqual(metrics(TOGGLE)[0],0,places=7)
        self.assertIsNone(metrics(TOGGLE)[1])
        self.assertAlmostEqual(metrics(TOGGLE)[2],0,places=7)
        with self.assertRaises(ValueError):
            pose(TOGGLE+.01)
        with self.assertRaises(ValueError):
            pose(1,0)


if __name__=="__main__":
    print("deg  |sin(mu)|  d_out/d_in  T_out/T_in")
    for d in (20,70,100,107):
        print(f"{d:3d}", *(f"{x:.6f}" for x in metrics(math.radians(d))))
    unittest.main(verbosity=2)
