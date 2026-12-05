"""Pure independent-spring worksheet, all areas or loads normalized by pi."""
from dataclasses import dataclass
from fractions import Fraction as F


def exact(x):
    if type(x) not in (int, F):
        raise ValueError("exact worksheet quantity required")
    return F(x)


@dataclass(frozen=True)
class PaperPad:
    area: F
    load: F
    visible: F
    energy: F


def indentation(radius, stiffness, depth, threshold=0):
    r, k, d, t = map(exact, (radius, stiffness, depth, threshold))
    if min(r, k) <= 0 or min(d, t) < 0:
        raise ValueError("bad worksheet domain")
    return PaperPad(2*r*d, k*r*d*d, max(F(0), 2*r*(d-t/k)), k*r*d**3/3)


def area_squared_at_load(radius, stiffness, load):
    r, k, load = map(exact, (radius, stiffness, load))
    if min(r, k) <= 0 or load < 0:
        raise ValueError("bad worksheet domain")
    return 4*r*load/k
