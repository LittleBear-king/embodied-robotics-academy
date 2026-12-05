"""Synthetic paper force balance; no hardware, settings, or I/O."""
from dataclasses import dataclass
from fractions import Fraction as Q


def exact(x):
    if type(x) not in (int, Q):
        raise ValueError("exact synthetic units only")
    return Q(x)


@dataclass(frozen=True)
class Evidence:
    required_left: Q
    required_right: Q
    remaining_left: Q
    remaining_right: Q
    status: str


def classify(half_span, offset, weight, normal, mu_left, mu_right):
    a, e, w, n, ml, mr = map(exact, (half_span, offset, weight, normal, mu_left, mu_right))
    if a <= 0 or abs(e) > a or min(w, n, ml, mr) < 0:
        raise ValueError("out of the worksheet domain")
    l, r = w*(a-e)/(2*a), w*(a+e)/(2*a)
    rem_l, rem_r = n*ml-l, n*mr-r
    low = min(rem_l, rem_r)
    status = "strict" if low > 0 else "edge" if low == 0 else "not_static"
    return Evidence(l, r, rem_l, rem_r, status)
