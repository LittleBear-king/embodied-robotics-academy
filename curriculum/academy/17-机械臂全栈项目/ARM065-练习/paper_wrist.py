"""Exact toy wrist wrenches. No device, motion controller, or I/O."""
from fractions import Fraction as Q


def exact(v):
    if type(v) not in (int, Q):
        raise ValueError("exact paper quantity required")
    return Q(v)


def vector(xs, count=3):
    v = tuple(map(exact, xs))
    if len(v) != count:
        raise ValueError("wrong vector length")
    return v


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def diff(a, b):
    return tuple(x-y for x, y in zip(a, b))


def gravity(rotation, mass, center, accel=5):
    rows = tuple(map(vector, rotation))
    m, g = map(exact, (mass, accel))
    if (len(rows) != 3 or m < 0 or g < 0
            or any(dot(x, y) != int(i == j)
                   for i, x in enumerate(rows) for j, y in enumerate(rows))
            or cross(rows[0], rows[1]) != rows[2]):
        raise ValueError("proper rotation and nonnegative scalars required")
    f = tuple(-m*g*j for j in rows[2])
    return f + cross(vector(center), f)


def residual(raw, bias, gravity_wrench):
    return diff(diff(vector(raw, 6), vector(bias, 6)), vector(gravity_wrench, 6))


def relocate(wrench, displacement):
    w = vector(wrench, 6)
    return w[:3] + diff(w[3:], cross(vector(displacement), w[:3]))
