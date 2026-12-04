from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import unittest
import sys

REV = "friction-paper-v1"

@dataclass(frozen=True)
class Frame:
    va: int | None = 2
    vb: int | None = 0
    normal: int | None = 8
    other_a: int | None = 0
    contact: bool | None = True
    epoch: int = 1
    tick: int = 9
    revision: str = REV
    axis: str = "paper+x"
    speed_unit: str = "mm/s"
    force_unit: str = "mN"

def solve(x):
    if (x.revision != REV or x.axis != "paper+x" or x.speed_unit != "mm/s"
            or x.force_unit != "mN" or type(x.epoch) is not int or x.epoch != 1
            or type(x.tick) is not int or x.tick < 0
            or x.contact is not None and type(x.contact) is not bool
            or any(a is not None and type(a) is not int
                   for a in (x.va, x.vb, x.normal, x.other_a))
            or x.normal is not None and x.normal < 0):
        return "INVALID", None, None, None, None
    if x.contact is False:
        if x.normal not in (None, 0):
            return "CONFLICT", None, None, None, None
        return "NO_CONTACT", None, F(0), F(0), None
    if x.contact is None or None in (x.normal, x.va, x.vb):
        return "UNKNOWN", None, None, None, None
    rel = x.va - x.vb
    if rel:
        fa = F(x.normal, 4) * (-1 if rel > 0 else 1)
        return "SLIP_PRESCRIBED", rel, fa, -fa, fa * rel
    if x.other_a is None:
        return "STATIC_UNKNOWN", 0, None, None, None
    bound = F(x.normal, 2)
    trial = -x.other_a
    if abs(trial) > bound:
        return "STATIC_INFEASIBLE", 0, None, None, None
    return "STATIC_CANDIDATE", 0, F(trial), F(-trial), F(0)

class Checks(unittest.TestCase):
    def test_sign(self):
        self.assertEqual(solve(Frame()), ("SLIP_PRESCRIBED", 2, -2, 2, -4))
        self.assertEqual(solve(Frame(2, 4)), ("SLIP_PRESCRIBED", -2, 2, -2, -4))
        self.assertEqual(solve(Frame(-2, -4)), ("SLIP_PRESCRIBED", 2, -2, 2, -4))

    def test_stick(self):
        for other, candidate in ((3, -3), (-3, 3), (4, -4), (-4, 4), (0, 0)):
            self.assertEqual(solve(Frame(2, 2, 8, other)),
                             ("STATIC_CANDIDATE", 0, candidate, -candidate, 0))
        self.assertEqual(solve(Frame(2, 2, 8, 5)), ("STATIC_INFEASIBLE", 0, None, None, None))
        self.assertEqual(solve(Frame(2, 2, 8, None)), ("STATIC_UNKNOWN", 0, None, None, None))

    def test_zero_and_absence(self):
        self.assertEqual(solve(Frame(normal=0)), ("SLIP_PRESCRIBED", 2, 0, 0, 0))
        self.assertEqual(solve(Frame(normal=None))[0], "UNKNOWN")
        self.assertEqual(solve(Frame(contact=None))[0], "UNKNOWN")
        self.assertEqual(solve(Frame(contact=False))[0], "CONFLICT")
        self.assertEqual(solve(Frame(contact=False, normal=0)), ("NO_CONTACT", None, 0, 0, None))

    def test_typed(self):
        for kw in (dict(force_unit="N"), dict(speed_unit="m/s"), dict(axis="paper-x"),
                   dict(epoch=2), dict(tick=-1), dict(revision="old"),
                   dict(va=True), dict(normal=-1), dict(contact=1)):
            self.assertEqual(solve(replace(Frame(), **kw))[0], "INVALID")
        self.assertEqual(solve(Frame(vb=None))[0], "UNKNOWN")

    def test_common_shift_and_exchange(self):
        self.assertEqual(solve(Frame(2, 4)), solve(Frame(7, 9)))
        a, b = solve(Frame(2, 4)), solve(Frame(4, 2))
        self.assertEqual((a[1], a[2], a[4]), (-b[1], b[3], b[4]))

    def test_grid(self):
        count = 0
        for a, b, n, other in product(range(-3, 4), range(-3, 4), range(7), range(-5, 6)):
            tag, rel, fa, fb, power = solve(Frame(a, b, n, other))
            if a == b:
                feasible = any(2 * abs(f) <= n and f + other == 0 for f in range(-5, 6))
                self.assertEqual(tag, "STATIC_CANDIDATE" if feasible else "STATIC_INFEASIBLE")
                if feasible:
                    self.assertEqual((fa, fb, power), (-other, other, 0))
            else:
                self.assertEqual((tag, rel, fa + fb, 4 * abs(fa)),
                                 ("SLIP_PRESCRIBED", a - b, 0, n))
                self.assertEqual(4 * power, -n * abs(a - b))
            count += 1
        self.assertEqual(count, 3773)

def report():
    print("friction-paper-v1; paper+x; mm/s; mN; paper mN*mm/s; hardware=UNVERIFIED")
    for label, x in (
        ("ground-fixed", Frame()), ("belt-faster", Frame(2, 4)),
        ("common-shift", Frame(7, 9)), ("static-edge", Frame(2, 2, 8, 4)),
        ("static-exceeded", Frame(2, 2, 8, 5)),
        ("missing-load", Frame(2, 2, 8, None)),
        ("zero-normal", Frame(normal=0)), ("unknown-normal", Frame(normal=None)),
        ("no-contact", Frame(normal=0, contact=False)),
        ("wrong-frame", Frame(axis="paper-x")),
    ):
        print(label, x.va, x.vb, x.normal, x.other_a, x.contact, *solve(x))
    print("grid=3773")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
    else:
        unittest.main()
