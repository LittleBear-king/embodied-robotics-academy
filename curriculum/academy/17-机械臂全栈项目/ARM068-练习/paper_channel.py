"""Synthetic piecewise affine sheet, no paths for devices or I/O."""
from dataclasses import dataclass
from fractions import Fraction


def q(x):
    if type(x) not in (int, Fraction):
        raise ValueError("exact sheet numbers only")
    return Fraction(x)


@dataclass(frozen=True)
class Proof:
    clearance: Fraction
    witness_depth: Fraction
    status: str


def classify(half, radius, chamfer, flare, offset, slope, depth):
    a, r, h, c, e, s, d = map(q, (half, radius, chamfer, flare, offset, slope, depth))
    if min(a, r) <= 0 or min(h, c, d) < 0:
        raise ValueError("out of sheet domain")
    depths = {Fraction(0), min(h, d), d}
    m, at = min((a+c*max(h-z, 0)-r-abs(e+s*z), z) for z in depths)
    state = "separated" if m > 0 else "touch" if m == 0 else "interference"
    return Proof(m, at, state)
