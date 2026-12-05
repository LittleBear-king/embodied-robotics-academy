"""Fixed two-dimensional worksheet spring, not a controller."""
from fractions import Fraction as F


def number(x):
    if type(x) not in (int, F):
        raise ValueError("exact worksheet numbers only")
    return F(x)


def pair(v):
    z = tuple(map(number, v))
    if len(z) != 2:
        raise ValueError("two components required")
    return z


def matrix(k):
    parts = tuple(map(pair, k))
    if len(parts) != 2:
        raise ValueError("matrix must be two by two")
    return parts


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def mul(k, p):
    return tuple(dot(row, p) for row in k)


def spring(k, e):
    m = matrix(k)
    a, c = m[0]
    d, b = m[1]
    if c != d or a <= 0 or a*b-c*d <= 0:
        raise ValueError("symmetric positive spring only")
    p = pair(e)
    f = mul(m, p)
    return tuple(-z for z in f), dot(p, f)/2


def work(k, path):
    """Signed ideal externally supplied work. Allows non-spring comparison."""
    m = matrix(k)
    pts = tuple(map(pair, path))
    if len(pts) < 2:
        raise ValueError("at least one segment")
    total = F(0)
    for start, end in zip(pts, pts[1:]):
        displacement = tuple(b-a for a, b in zip(start, end))
        middle = tuple((a+b)/2 for a, b in zip(start, end))
        total += dot(mul(m, middle), displacement)
    return total
