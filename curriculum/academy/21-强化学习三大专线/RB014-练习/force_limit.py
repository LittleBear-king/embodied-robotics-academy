from dataclasses import dataclass, replace
from itertools import product
import unittest
import sys

REV = "effort-paper-v1"

@dataclass(frozen=True)
class Request:
    a: int = 7
    b: int = 3
    unit: str = "mNm"
    axis: str = "paper-joint"
    revision: str = REV
    epoch: int = 3
    tick: int = 9

@dataclass(frozen=True)
class Evidence:
    reading: int
    kind: str = "contact"
    unit: str = "mN"
    site: str = "paper-foot"
    revision: str = REV
    epoch: int = 3
    tick: int = 9
    source: str = "independent-paper"

def clamp(x, lo, hi):
    return min(hi, max(lo, x))

def evaluate(c, rows=()):
    if (c.unit != "mNm" or c.axis != "paper-joint" or c.revision != REV
            or type(c.epoch) is not int or c.epoch != 3
            or type(c.tick) is not int or c.tick < 0
            or type(c.a) is not int or type(c.b) is not int):
        return ("BAD_REQUEST", None, None, None, "NOT_EVALUATED", None, 0)
    ua, ub = clamp(c.a, -5, 5), clamp(c.b, -4, 4)
    pre = 2 * ua - ub
    adopted = clamp(pre, -6, 6)
    good = [x.reading for x in rows if
            x.kind == "contact" and x.unit == "mN" and x.site == "paper-foot"
            and x.revision == c.revision and type(x.epoch) is int and x.epoch == c.epoch
            and type(x.tick) is int and x.tick == c.tick and x.source == "independent-paper"
            and type(x.reading) is int and x.reading >= 0]
    if len(good) != 1:
        tag, value = ("AMBIGUOUS" if good else "UNKNOWN"), None
    else:
        value = good[0]
        tag = "SAMPLE_WITHIN" if value <= 8 else "SAMPLE_OUTSIDE"
    return "VALID", (ua, ub), pre, adopted, tag, value, len(good)

class Checks(unittest.TestCase):
    def test_stages(self):
        self.assertEqual(evaluate(Request(), (Evidence(7),)),
                         ("VALID", (5, 3), 7, 6, "SAMPLE_WITHIN", 7, 1))
        self.assertEqual(evaluate(Request(5, -4))[1:4], ((5, -4), 14, 6))
        self.assertEqual(evaluate(Request(-5, 4))[1:4], ((-5, 4), -14, -6))

    def test_same_joint_different_history(self):
        self.assertEqual(evaluate(Request(5, 4))[1:4], ((5, 4), 6, 6))
        self.assertEqual(evaluate(Request(6, 3))[1:4], ((5, 3), 7, 6))
        self.assertEqual(evaluate(Request(2, 4))[1:4], ((2, 4), 0, 0))
        self.assertEqual(evaluate(Request(0, 0))[1:4], ((0, 0), 0, 0))

    def test_same_effort_different_contact(self):
        for n, tag in ((0, "SAMPLE_WITHIN"), (8, "SAMPLE_WITHIN"), (9, "SAMPLE_OUTSIDE")):
            self.assertEqual(evaluate(Request(), (Evidence(n),))[3:6], (6, tag, n))
        self.assertEqual(evaluate(Request())[3:6], (6, "UNKNOWN", None))

    def test_contact_identity(self):
        e = Evidence(8)
        for changes in (dict(unit="mNm"), dict(kind="torque"), dict(source="echo"),
                        dict(site="other-foot"), dict(revision="old"), dict(epoch=2),
                        dict(tick=10), dict(reading=True), dict(reading=-1)):
            self.assertEqual(evaluate(Request(), (replace(e, **changes),))[4:],
                             ("UNKNOWN", None, 0))
        for rows in ((e, e), (Evidence(9), e), (e, Evidence(9))):
            self.assertEqual(evaluate(Request(), rows)[4:], ("AMBIGUOUS", None, 2))

    def test_request_identity(self):
        c = Request()
        for changes in (dict(unit="mN"), dict(a=False), dict(tick=-1), dict(axis="other"),
                        dict(epoch=2), dict(revision="older")):
            self.assertEqual(evaluate(replace(c, **changes), (Evidence(3),)),
                             ("BAD_REQUEST", None, None, None, "NOT_EVALUATED", None, 0))

    def test_integer_grid(self):
        count = 0
        for a, b in product(range(-15, 16), repeat=2):
            xa = min(range(-5, 6), key=lambda x: abs(x-a))
            xb = min(range(-4, 5), key=lambda x: abs(x-b))
            effort = sum([xa, xa, -xb])
            final = min(range(-6, 7), key=lambda x: abs(x-effort))
            self.assertEqual(evaluate(Request(a, b))[1:4], ((xa, xb), effort, final))
            count += 1
        self.assertEqual(count, 961)

def report():
    print("effort-paper-v1; a,b/pre/adopted=mNm; contact=mN; epoch=3 tick=9 physical=UNVERIFIED")
    for name, req, rows in (
        ("native-and-joint-clip", Request(), (Evidence(8),)),
        ("same-adopted-no-clip", Request(5, 4), (Evidence(8),)),
        ("same-adopted-contact-high", Request(), (Evidence(9),)),
        ("same-adopted-no-contact", Request(), ()),
        ("local-limits-only-insufficient", Request(5, -4), (Evidence(0),)),
        ("cancelled-not-inactive", Request(2, 4), (Evidence(0),)),
        ("echo-is-not-contact", Request(), (Evidence(8, source="echo"),)),
        ("duplicate-contact", Request(), (Evidence(7), Evidence(8))),
    ):
        print(name, (req.a, req.b), evaluate(req, rows))
    print("grid=961")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
    else:
        unittest.main()
