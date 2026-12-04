"""Offline synthetic increments. No controllers, hardware, or I/O."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import accumulate


def exact(x):
    if type(x) not in (F, int):
        raise ValueError("exact paper grid only")
    return F(x)


@dataclass(frozen=True)
class Row:
    reference: F
    shifted: F
    observed: F
    read_increment: F
    used_increment: F
    delay: F
    limited: F
    residual: F


def trace(increments, lag, cap, origin=0):
    if type(lag) is not int or lag < 0:
        raise ValueError("lag is a nonnegative integral tick count")
    cap, origin = exact(cap), exact(origin)
    if cap < 0:
        raise ValueError("nonnegative cap required")
    ds = tuple(map(exact, increments))
    refs = tuple(accumulate(ds, initial=origin))
    replay = origin
    result = []
    for k, ref in enumerate(refs):
        u = ds[k-lag-1] if k > lag else F(0)
        a = max(-cap, min(cap, u))
        replay += a
        shifted = refs[max(0, k-lag)]
        result.append(Row(ref, shifted, replay, u, a, ref-shifted,
                          shifted-replay, ref-replay))
    return tuple(result)
