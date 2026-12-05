"""Synthetic 2D slice of a pinhole, not a camera interface."""
from dataclasses import dataclass
from fractions import Fraction as Q


def number(x):
    if type(x) not in (int, Q):
        raise ValueError("exact paper quantity required")
    return Q(x)


def band(pair):
    a, b = map(number, pair)
    if a >= b:
        raise ValueError("nonzero ordered interval required")
    return a, b


@dataclass(frozen=True)
class Result:
    projection: tuple
    whole_viewport: bool
    shadow: bool
    span_proxy: bool


def assess(focal, axis, viewport, target, target_z, threshold, blocker=None):
    f, a, z, t = map(number, (focal, axis, target_z, threshold))
    lo, hi = band(viewport)
    x0, x1 = band(target)
    if min(f, z, t) <= 0:
        raise ValueError("positive worksheet depths and thresholds")
    p0, p1 = a+f*x0/z, a+f*x1/z
    shadow = False
    if blocker is not None:
        zo, c, d = map(number, blocker)
        if zo <= 0 or c >= d:
            raise ValueError("bad blocker")
        if zo < z:
            q0, q1 = a+f*c/zo, a+f*d/zo
            shadow = max(p0, q0) <= min(p1, q1)
    return Result((p0, p1), lo <= p0 and p1 <= hi, shadow, p1-p0 >= t)


def ruler_ratio(target_depth, ruler_depth):
    t, r = map(number, (target_depth, ruler_depth))
    if min(t, r) <= 0:
        raise ValueError("positive depths")
    return r/t
