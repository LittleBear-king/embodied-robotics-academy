"""Imaginary integer clock tree. No real clock control interface."""

from fractions import Fraction

NODES = (("pfd", 6, 12), ("vco", 96, 240), ("output", 24, 72))


def ratios(r, n, p):
    fields = ((r, 1, 4), (n, 8, 20), (p, 1, 8))
    if not all(type(value) is int and lower <= value <= upper for value, lower, upper in fields):
        return None
    return Fraction(1, r), Fraction(n, r), Fraction(n, r*p)


def judge(r, n, p, source=24):
    scale = ratios(r, n, p)
    if scale is None:
        return ("fields",), None, None
    if type(source) not in (int, Fraction) or source <= 0:
        raise ValueError("positive exact paper source required")
    values = tuple(source * ratio for ratio in scale)
    errors = tuple(name for (name, lo, hi), value in zip(NODES, values) if not lo <= value <= hi)
    return errors, values, values[-1] == 48


def source_interval(r, n, p):
    scale = ratios(r, n, p)
    if scale is None:
        return None
    lower = max(Fraction(lo)/ratio for (_, lo, _), ratio in zip(NODES, scale))
    upper = min(Fraction(hi)/ratio for (_, _, hi), ratio in zip(NODES, scale))
    return (lower, upper) if lower <= upper else None
