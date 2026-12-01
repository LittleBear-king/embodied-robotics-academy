"""Exact paper-only, simple planetary kinematics. No hardware or CAD."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Stage:
    sun: int
    ring: int

    def __post_init__(self):
        if type(self.sun) is not int or type(self.ring) is not int or not 0 < self.sun < self.ring:
            raise ValueError("requires ordered positive integer tooth counts; no assembly validation")

    @property
    def ratio(self):
        return F(self.sun + self.ring, self.sun)

    def carrier(self, s, r):
        return (self.sun * F(s) + self.ring * F(r)) / (self.sun + self.ring)

    def residual(self, s, r, c):
        return self.sun * (F(s) - F(c)) + self.ring * (F(r) - F(c))


# Columns: signed sun, ring and carrier rates; shared illustrative rpm units.
fixture = ((120, 8, 36), (-120, -8, -36), (0, 0, 0))


def estimate_ratio(rows):
    xy = [(F(c) - F(r), F(s) - F(r)) for s, r, c in rows]
    xx = sum(x*x for x, y in xy)
    if not xx:
        raise ValueError("ratio not identifiable without carrier/ring relative motion")
    return sum(x*y for x, y in xy) / xx


if __name__ == "__main__":
    stage = Stage(20, 60)
    print("SYNTHETIC KINEMATICS ONLY")
    print("fixed ring sun/carrier:", stage.ratio)
    print("signed carrier speeds for sun +/-120:", stage.carrier(120, 0), stage.carrier(-120, 0))
    print("fixture residuals:", [stage.residual(*v) for v in fixture])
    print("correct relative fit:", estimate_ratio(fixture))
    print("incorrectly assuming fixed ring:", estimate_ratio((s, 0, c) for s, _, c in fixture))
