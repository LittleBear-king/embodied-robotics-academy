from fractions import Fraction as F
from itertools import product

B = (4, -3)
M = ((2, 1), (1, -1))
N = ((1, 2), (0, 1))
R = ((1, 2), (2, 4))


def same(label, got, want):
    if got != want:
        raise ValueError(f"{label}: {got!r} != {want!r}")


def dot(a, b):
    return sum(i * j for i, j in zip(a, b))


def mv(a, x):
    return tuple(dot(row, x) for row in a)


def plus(x, y):
    return tuple(a + b for a, b in zip(x, y))


def sub(x, y):
    return tuple(a - b for a, b in zip(x, y))


def forward(x):
    return plus(mv(M, x), B)


def elimination(z):
    # x2 = x1 - z2, then substitute into the first line.
    a = (F(z[0]) + z[1]) / 3
    return a, a - z[1]


def determinant(rows):
    (a, b), (c, d) = rows
    return a * d - b * c


def cramer(rows, z):
    (a, b), (c, d) = rows
    det = determinant(rows)
    z1, z2 = z
    return (
        F(determinant(((z1, b), (z2, d)))) / det,
        F(determinant(((a, z1), (c, z2)))) / det,
    )


def pull(a, w):
    return mv(tuple(zip(*a)), w)


def main():
    fixtures = {
        (0, 0): (4, -3),
        (1, 0): (6, -2),
        (0, 1): (5, -4),
        (2, -1): (7, 0),
        (-1, 2): (4, -6),
        (-1, 3): (5, -7),
    }
    for x, y in fixtures.items():
        same("named fixture", forward(x), y)
    delta = sub(fixtures[(2, -1)], fixtures[(-1, 2)])
    same("fixed signed delta", delta, (3, 6))
    same("bias does not enter delta", mv(M, (3, -3)), delta)

    grid = tuple(product(range(-4, 5), repeat=2))
    image = {mv(M, x) for x in grid}
    hits = 0
    for z in grid:
        x = elimination(z)
        same("elimination versus Cramer", x, cramer(M, z))
        same("new-origin centered round trip", forward(x), plus(z, B))
        same("old-position round trip", elimination(sub(forward(z), B)), z)
        same("fractional exact inverse", elimination(mv(M, (F(z[0], 7), F(z[1], 5)))),
             (F(z[0], 7), F(z[1], 5)))
        congruent = sum(z) % 3 == 0
        same("denominator criterion", all(v.denominator == 1 for v in x), congruent)
        same("direct integer image", z in image, congruent)
        hits += congruent
    same("integer image count", hits, 27)
    w = (5, -2)
    for a in (M, N):
        for z in grid:
            same("dual pairing", dot(w, mv(a, z)), dot(pull(a, w), z))
    same("non-symmetric correct", dot(pull(N, w), (1, -1)), -3)
    same("non-symmetric mutation", dot(mv(N, w), (1, -1)), 3)
    for x, y in fixtures.items():
        same("absolute score", dot(w, y), dot(pull(M, w), x) + dot(w, B))
    same("absolute offset at origin", dot(w, B), 26)

    flip = lambda x: x[::-1]
    for z in grid:
        same("shared permutation mutation passes cycle",
             flip(elimination(sub(forward(flip(z)), B))), z)
    same("independent witness exposes shared permutation", forward(flip((1, 0))), (5, -4))
    same("independent witness correct left column", fixtures[(1, 0)], (6, -2))
    same("rank deficient", determinant(R), 0)
    same("same output witness 1", mv(R, (3, 0)), (3, 6))
    same("same output witness 2", mv(R, (1, 1)), (3, 6))
    same("non-image certificate on matrix", pull(R, (-2, 1)), (0, 0))
    same("non-image certificate on record", dot((-2, 1), (3, 7)), 1)
    print("HM037 offline paper arithmetic PASS")
    print("named_position_records=6 rational_grid_records=81 integer_image_hits=27")
    print("dual_pairings=162; named holdout, shared-mutation, and rank witnesses PASS")


if __name__ == "__main__":
    main()
