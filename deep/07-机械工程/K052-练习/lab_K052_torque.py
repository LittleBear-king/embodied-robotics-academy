"""Pure paper mode ledger. No device angles, commands, or ratings."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Span:
    duration: int
    acceleration: int
    gravity_compensation: int
    velocity_sign: int


SPANS=(Span(1,2,3,1),Span(2,-1,3,-1),Span(3,-2,1,-1))


def pieces(s,inertia=2,friction=1):
    if s.duration<=0 or inertia<=0 or friction<0 or s.velocity_sign not in (-1,1):
        raise ValueError("invalid paper case or stationary friction undefined")
    return inertia*s.acceleration,s.gravity_compensation,friction*s.velocity_sign


def report(spans):
    if not spans:
        raise ValueError("no paper spans")
    totals=tuple(sum(pieces(s)) for s in spans)
    total_time=sum(s.duration for s in spans)
    return (totals,max(map(abs,totals)),
            Q(sum(s.duration*t*t for s,t in zip(spans,totals)),total_time),
            Q(sum(s.duration*t for s,t in zip(spans,totals)),total_time))


class Checks(unittest.TestCase):
    def test_signed_components(self):
        self.assertEqual(tuple(map(pieces,SPANS)),((4,3,1),(-2,3,-1),(-4,1,-1)))
        self.assertEqual(report(SPANS),((8,0,-4),8,Q(56,3),Q(-2,3)))

    def test_explicit_expansion_independent(self):
        expanded=(8,0,0,-4,-4,-4)
        self.assertEqual(report(SPANS)[2],Q(sum(v*v for v in expanded),len(expanded)))
        self.assertNotEqual(report(SPANS)[2],Q(8*8+4*4,3))

    def test_friction_always_opposes_velocity_as_load(self):
        for s in SPANS:
            friction_compensation=pieces(s)[2]
            self.assertGreater(friction_compensation*s.velocity_sign,0)
            self.assertLess(-friction_compensation*s.velocity_sign,0)

    def test_zero_net_not_zero_terms(self):
        parts=pieces(SPANS[1])
        self.assertEqual(sum(parts),0)
        self.assertEqual(sum(map(abs,parts)),6)

    def test_reject_undefined(self):
        for s in (Span(0,1,2,1),Span(1,1,2,0)):
            with self.assertRaises(ValueError):
                pieces(s)
        with self.assertRaises(ValueError):
            report(())


if __name__=="__main__":
    unittest.main(verbosity=2)
