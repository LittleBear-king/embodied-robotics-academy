"""Dimensionless paper bounds; no physical values, acquisition or device I/O."""
from fractions import Fraction


def review(first, second, limit):
    a, b = first
    c, d = second
    if (not all(type(k) in (int, Fraction) for k in (a, b, c, d, limit))
            or not (0 < a <= b and 0 < c <= d and limit > 0)):
        raise ValueError("invalid paper interval")
    low = a*c*Fraction(69, 100)
    high = b*d*Fraction(70, 100)
    result = "supported" if high <= limit else "exceeds" if low > limit else "unresolved"
    return result, low, high
