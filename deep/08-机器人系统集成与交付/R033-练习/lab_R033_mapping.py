"""Paper mapping for synthetic joints, no commands, I/O or devices."""
from dataclasses import dataclass
from math import isclose, radians, sin, cos
import unittest


@dataclass(frozen=True)
class Joint:
    label: str
    zero: int
    sign: int
    degrees_per_tick: float
    lo: int
    hi: int

    def angle(self, tick):
        if type(tick) is not int or not self.lo <= tick <= self.hi:
            raise ValueError("tick outside synthetic integer domain")
        return radians(self.degrees_per_tick * (tick - self.zero) * self.sign)


LEFT = Joint("left", 1030, +1, 0.5, 990, 1070)
RIGHT = Joint("right", 790, -1, 0.5, 750, 830)
LEVER = 0.10


def witness(angle):
    """Virtual marker whose neutral coordinates are (0, 0, -0.10) m."""
    return -LEVER*sin(angle), 0., -LEVER*cos(angle)


RECEIPTS = (
    # order label, tick, expected degrees, marker x in m (tabulated)
    ("left", 1030, 0., 0.),
    ("left", 1050, +10., -0.017364817766693),
    ("left", 1000, -15., +0.025881904510252),
    ("right", 790, 0., 0.),
    ("right", 770, +10., -0.017364817766693),
    ("right", 820, -15., +0.025881904510252),
)


def failures(candidate):
    out=[]
    for name,tick,deg,x in RECEIPTS:
        angle=candidate[name].angle(tick)
        if not isclose(angle, radians(deg), abs_tol=1e-12):
            out.append((name,tick,"angle"))
        if not isclose(witness(angle)[0], x, abs_tol=1e-12):
            out.append((name,tick,"marker-x"))
    return out


class Checks(unittest.TestCase):
    def test_paper_receipts(self):
        self.assertEqual(failures({"left":LEFT, "right":RIGHT}), [])

    def test_sign_and_zero_are_separate(self):
        wrong_sign=Joint("right",790,+1,.5,750,830)
        wrong_zero=Joint("right",800,-1,.5,750,830)
        self.assertEqual(wrong_sign.angle(790),0.)
        self.assertIn(("right",770,"marker-x"),failures({"left":LEFT,"right":wrong_sign}))
        self.assertIn(("right",790,"angle"),failures({"left":LEFT,"right":wrong_zero}))

    def test_scale_and_unit_negative_witness(self):
        wrong=Joint("right",790,-1,1.,750,830)
        self.assertIn(("right",770,"angle"),failures({"left":LEFT,"right":wrong}))
        self.assertNotAlmostEqual(witness(10.)[0],RECEIPTS[4][3])

    def test_y_axis_rotation_sign_and_radius(self):
        for q,x in ((0.,0.),(90.,-LEVER),(-90.,LEVER)):
            p=witness(radians(q))
            self.assertAlmostEqual(p[0],x)
            self.assertAlmostEqual(sum(a*a for a in p),LEVER**2)

    def test_signed_spans_and_domain(self):
        for j in (LEFT,RIGHT):
            self.assertAlmostEqual(abs(j.angle(j.hi)-j.angle(j.lo)),radians(40))
            for bad in (j.lo-1,j.hi+1,True,1.5,"1030"):
                with self.assertRaises(ValueError):
                    j.angle(bad)

    def test_shared_wrong_geometry_is_not_a_measurement(self):
        x,y,z=witness(radians(10.))
        self.assertAlmostEqual(sum(v*v for v in (x,y,z)), LEVER**2)
        self.assertAlmostEqual(sum(v*v for v in (-x,y,z)), LEVER**2)
        self.assertNotAlmostEqual(-x, RECEIPTS[1][3])


if __name__ == "__main__":
    for name,tick,_,_ in RECEIPTS:
        j = {"left":LEFT,"right":RIGHT}[name]
        q = j.angle(tick)
        print(name, tick, f"q_rad={q:+.9f}", f"x_m={witness(q)[0]:+.9f}")
    unittest.main(verbosity=2)
