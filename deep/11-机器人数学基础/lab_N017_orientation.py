"""Exact classroom determinants and frame orientation; no external inputs."""
from fractions import Fraction as Q


def det2(cols):
    (a, b), (c, d) = cols
    return a*d-b*c


def difference(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


def twice_signed_area(points):
    a, b, c = points
    return det2((difference(b, a), difference(c, a)))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def det3(cols):
    a, b, c = cols
    return dot(a, cross(b, c))


def product(a, b):
    rows = list(zip(*a, strict=True))
    return tuple(tuple(dot(row, col) for row in rows) for col in b)


p = ((1, 2), (4, 2), (2, 4))
q = tuple((-x+10, y+7) for x, y in p)
assert twice_signed_area(p) == 6
assert twice_signed_area(q) == -6
assert twice_signed_area(tuple((x+100, y-33) for x, y in p)) == 6
assert twice_signed_area((p[0], p[2], p[1])) == -6
assert Q(abs(twice_signed_area(q)), 2) == 3
print("PASS 1 | reflection flips sign, translation does not; positive area is 3")

rotate = ((0, 1, 0), (-1, 0, 0), (0, 0, 1))
mirror = ((-1, 0, 0), (0, 1, 0), (0, 0, 1))
shear = ((1, 0, 0), (2, 1, 0), (0, 0, 1))
for M, want in ((rotate, 1), (mirror, -1), (shear, 1)):
    assert det3(M) == want
assert det3(product(mirror, rotate)) == -1
assert det3(product(mirror, mirror)) == 1
assert dot(shear[0], shear[1]) != 0
assert dot(mirror[0], mirror[1]) == 0
print("PASS 2 | orthogonality and determinant +1 are independent gates")

delta = Q(1, 10**6)
near = ((1, 0, 0), (1, delta, 0), (0, 0, 2))
flat = ((1, 0, 0), (1, 0, 0), (0, 0, 2))
assert det3(near) == 2*delta != det3(flat)
small = tuple(tuple(Q(x, 1000) for x in col) for col in near)
assert det3(small) == det3(near)/10**9
assert Q(1, 6)*abs(det3(near)) == Q(1, 3_000_000)
print("PASS 3 | signed volume scales cubically; exact near-collapse is not degeneracy")
