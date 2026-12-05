"""Exact residual conversion in declared synthetic coordinate models only."""
from fractions import Fraction as F


def q(x):
    if type(x) not in (int, F):
        raise ValueError("exact paper values only")
    return F(x)


def front_delta(z, fx, fy, du, dv):
    z, fx, fy, du, dv = map(q, (z, fx, fy, du, dv))
    if min(z, fx, fy) <= 0:
        raise ValueError("positive depth and focal scales required")
    return z*du/fx, z*dv/fy


def tilted_delta(z0, focal, a, b, axis, u0, u1):
    z, f, aa, bb, c, p, r = map(q, (z0, focal, a, b, axis, u0, u1))
    if min(z, f, aa) <= 0 or aa*aa+bb*bb != 1:
        raise ValueError("positive parameters and a unit tangent required")
    v0, v1 = p-c, r-c
    d0, d1 = f*aa-bb*v0, f*aa-bb*v1
    if min(d0, d1) <= 0:
        raise ValueError("outside the forward ray-line domain")
    return z*f*aa*(v1-v0)/(d0*d1)
