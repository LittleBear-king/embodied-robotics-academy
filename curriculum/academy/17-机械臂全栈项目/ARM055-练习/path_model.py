"""Pure synthetic example; no external input, units, device or controller."""
from fractions import Fraction as F
from math import sin, cos, pi


def situation(s):
    if type(s) not in (int, F) or not 0 <= s <= 1:
        raise ValueError("exact s in [0, 1] required")
    angle = float(s)*pi/2
    u, v = cos(angle), sin(angle)
    x = 1-2*s
    d = F(1)+x*x
    return (u-v, u+v), (x, F(1)), d, (4-d)/(4*d)


def endpoint_interpolation_is_inside_radius(s):
    _, _, d, _ = situation(s)
    return d < 2
