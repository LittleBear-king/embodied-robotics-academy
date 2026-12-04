"""Closed disks and an affine paper segment, no robot or I/O."""
from fractions import Fraction as F
from dataclasses import dataclass


def scalar(x):
    if type(x) not in (int, F):
        raise ValueError("paper values must be exact")
    return F(x)


def point(xy):
    if type(xy) not in (tuple, list) or len(xy) != 2:
        raise ValueError("a pair required")
    return tuple(map(scalar, xy))


def delta(a, b):
    return (a[0]-b[0], a[1]-b[1])


def dot(a, b):
    return a[0]*b[0]+a[1]*b[1]


@dataclass(frozen=True)
class Result:
    minimum_parameter: F
    distance_squared: F
    contact: bool


def segment(a, b, o, radius_sum):
    a, b, o = map(point, (a, b, o))
    r = scalar(radius_sum)
    if r < 0:
        raise ValueError("nonnegative sum required")
    u, d = delta(a, o), delta(b, a)
    dd = dot(d, d)
    s = max(F(0), min(F(1), -dot(d, u)/dd)) if dd else F(0)
    v = (u[0]+s*d[0], u[1]+s*d[1])
    f = dot(v, v)
    return Result(s, f, f <= r*r)
