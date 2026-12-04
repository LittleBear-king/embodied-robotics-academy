"""Finite arithmetic for imaginary capture records. No clock or device access."""
from fractions import Fraction


def lifts(a, b, m, lo, hi, wraps=None):
    if (any(type(x) is not int for x in (a, b, m, lo, hi))
            or m < 2 or not (0 <= a < m and 0 <= b < m and 0 <= lo <= hi)
            or (wraps is not None and (type(wraps) is not int or wraps < 0))):
        raise ValueError("invalid finite capture contract")
    if wraps is not None:
        elapsed = b - a + wraps*m
        return (elapsed,) if lo <= elapsed <= hi else ()
    residue = (b-a) % m
    first = lo + (residue-lo) % m
    return tuple(range(first, hi+1, m))


def evaluate(left, right, modulus, bounds, adjacent, tick=None, wraps=None):
    if not (len(left) == len(right) == 4 and all(isinstance(k, str) and k for k in (*left[:3], *right[:3]))):
        raise ValueError("invalid capture identity")
    if left[:3] != right[:3] or left[2] not in {"rising", "falling"}:
        return "unmatched", (), None
    if bounds is None:
        return "no-bound", (), None
    if adjacent is not None and type(adjacent) is not bool:
        raise ValueError("invalid adjacency status")
    if tick is not None and (not isinstance(tick, Fraction) or tick <= 0):
        raise ValueError("invalid exact tick duration")
    possible = lifts(left[3], right[3], modulus, *bounds, wraps)
    if not possible:
        return "inconsistent", possible, None
    if len(possible) > 1:
        return "ambiguous", possible, None
    if possible == (0,):
        return "unresolved-zero", possible, None
    if adjacent is not True:
        return "span-only", possible, None
    if tick is None:
        return "ticks-only", possible, None
    return "period", possible, possible[0] * tick
