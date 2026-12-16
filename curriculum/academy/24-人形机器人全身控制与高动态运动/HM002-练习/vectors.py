"""Static pencil-and-paper vectors; no physical model, device, or engine."""
from fractions import Fraction as F
from itertools import permutations

R = (2, 1, 0)
V = (0, 3, 0)
N = (0, 1, 0)
SHIFT = (1, 0, 0)
ROT = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
MIRROR = ((-1, 0, 0), (0, 1, 0), (0, 0, 1))


def must(condition, note):
    if not condition:
        raise RuntimeError(note)


def dot(a, b):
    return sum(F(x) * F(y) for x, y in zip(a, b, strict=True))


def matvec(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def determinant(rows):
    total = F(0)
    for permutation in permutations(range(3)):
        inversions = sum(i > j for index, i in enumerate(permutation)
                         for j in permutation[index+1:])
        a, b, c = (F(rows[k][p]) for k, p in enumerate(permutation))
        total += (-1)**inversions * a * b * c
    return total


def cross_by_volume(a, b):
    basis = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    return tuple(determinant((e, a, b)) for e in basis)


def main():
    base = cross(R, V)
    must(base == cross_by_volume(R, V) == (0, 0, 6), "base")
    must(dot(V, N) == 3 and dot(V, tuple(-x for x in N)) == -3, "normal sign")
    moved = tuple(a-b for a, b in zip(R, SHIFT, strict=True))
    must(cross(moved, V) == cross_by_volume(moved, V) == (0, 0, 3), "origin")
    for matrix, sign in ((ROT, 1), (MIRROR, -1)):
        columns = tuple(zip(*matrix, strict=True))
        must(all(dot(a,b) == int(i == j) for i,a in enumerate(columns)
                 for j,b in enumerate(columns)), "orthogonal")
        r, v, n = (matvec(matrix, x) for x in (R, V, N))
        expected = tuple(sign*x for x in matvec(matrix, base))
        must(determinant(matrix) == sign, "orientation")
        must(cross(r, v) == cross_by_volume(r, v) == expected, "cross parity")
        must(dot(v, n) == 3, "normal projection under joint transform")
        print(f"det={sign} axial=" + ",".join(map(str, expected)) + " projection=3")
    must(cross(V, R) == (0, 0, -6), "operand order")
    must(cross(R, R) == (0, 0, 0), "collinear")
    print("base=0,0,6 moved_origin=0,0,3 reversed_normal_projection=-3")
    print("checks=volume_cross,proper_rotation,reflection,origin_shift,reversed_normal,operand_order,collinear")


if __name__ == "__main__":
    main()
