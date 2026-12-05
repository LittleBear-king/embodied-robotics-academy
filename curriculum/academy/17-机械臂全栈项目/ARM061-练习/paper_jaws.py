"""One-dimensional worksheet only. No actuator, device, or I/O."""
from dataclasses import dataclass
from fractions import Fraction as F


def q(x):
    if type(x) not in (int, F):
        raise ValueError("exact worksheet units required")
    return F(x)


def interval(bounds):
    a, b = map(q, bounds)
    if a > b:
        raise ValueError("reversed range")
    return a, b


def edges(gap, width, offset):
    g, w, e = map(q, (gap, width, offset))
    if min(g, w) <= 0:
        raise ValueError("positive gap and width required")
    left, right = -g / 2, g / 2
    return e - w / 2 - left, right - (e + w / 2)


@dataclass(frozen=True)
class Evidence:
    min_left: F
    min_right: F
    proved: bool


def certify(gap, width, offset, required=0):
    g0, _ = interval(gap)
    _, w1 = interval(width)
    w0, _ = interval(width)
    e0, e1 = interval(offset)
    req = q(required)
    if g0 <= 0 or w0 <= 0 or req < 0:
        raise ValueError("invalid worksheet bounds")
    l, _ = edges(g0, w1, e0)
    _, r = edges(g0, w1, e1)
    return Evidence(l, r, min(l, r) > req)


def contact_line(width, offset):
    w, e = map(q, (width, offset))
    if w <= 0:
        raise ValueError("positive width required")
    return w + 2*abs(e), ("right" if e > 0 else "left" if e < 0 else "both")
