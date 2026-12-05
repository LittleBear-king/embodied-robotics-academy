"""Only algebra on synthetic worksheet values; no feedback controller."""
from dataclasses import dataclass
from fractions import Fraction


def exact(x):
    if type(x) not in (int, Fraction):
        raise ValueError("exact worksheet quantity required")
    return Fraction(x)


@dataclass(frozen=True)
class FloatShare:
    travel: Fraction
    wall_load: Fraction
    stop_load: Fraction
    status: str


def floating(k_float, k_wall, limit, offset):
    k, w, l, d = map(exact, (k_float, k_wall, limit, offset))
    if min(k, w) <= 0 or min(l, d) < 0:
        raise ValueError("invalid worksheet domain")
    free = w*d/(k+w)
    q = min(free, l)
    f = w*(d-q)
    label = "interior" if free < l else "touch" if free == l else "blocked"
    return FloatShare(q, f, f-k*q, label)


@dataclass(frozen=True)
class Request:
    status: str
    minimum_error: Fraction | None


def requested(gain, cap, demand):
    g, u, d = map(exact, (gain, cap, demand))
    if g <= 0 or min(u, d) < 0:
        raise ValueError("invalid worksheet domain")
    if d > u:
        return Request("no_static_solution", None)
    return Request("edge_ray" if d == u else "unique", d/g)
