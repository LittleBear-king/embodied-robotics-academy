"""Exact-rational paper locator model; no hardware limits or commands."""
from fractions import Fraction as Q
import sys
import unittest


def cross(r, n):
    x, y, z = r
    a, b, c = n
    return (y*c-z*b, z*a-x*c, x*b-y*a)


def row(point, normal):
    return [*normal, *cross(point, normal)]


def rref(data, ncols):
    a = [list(map(Q, r)) for r in data]
    pivots = []
    for j in range(ncols):
        k = len(pivots)
        found = next((i for i in range(k, len(a)) if a[i][j]), None)
        if found is None:
            continue
        a[k], a[found] = a[found], a[k]
        a[k] = [x/a[k][j] for x in a[k]]
        for i in range(len(a)):
            if i != k and a[i][j]:
                v = a[i][j]
                a[i] = [x-v*y for x, y in zip(a[i], a[k], strict=True)]
        pivots.append(j)
    return a, pivots


def diagnose(rows, offsets):
    a, p = rref([r+[d] for r, d in zip(rows, offsets, strict=True)], 6)
    if any(not any(r[:6]) and r[6] for r in a):
        return len(p), "incompatible", None
    if len(p) != 6:
        return len(p), "underdetermined", None
    return len(p), "unique", tuple(a[i][6] for i in range(6))


Z, Y, X = (0, 0, 1), (0, 1, 0), (1, 0, 0)
POINTS = ((0,0,0),(4,0,0),(0,3,0),(0,0,0),(4,0,0),(0,0,0))
NORMALS = (Z, Z, Z, Y, Y, X)
BASE = [row(p, n) for p,n in zip(POINTS, NORMALS, strict=True)]
OFF = [0, 0, 0, 0, Q(1,10), 0]


def cases():
    yield "3-2-1", BASE, OFF
    yield "missing tertiary", BASE[:-1], OFF[:-1]
    yield "collinear primary", BASE[:2]+[row((2,0,0),Z)]+BASE[3:], OFF
    yield "redundant consistent", BASE+[row((2,0,0),Y)], OFF+[Q(1,20)]
    yield "redundant conflicting", BASE+[row((2,0,0),Y)], OFF+[Q(1,10)]


def transferred_y(x_station, tau):
    return tau[1] + x_station*tau[5]


class Tests(unittest.TestCase):
    def test_rows_and_direction(self):
        self.assertEqual(BASE[1], [0,0,1,0,-4,0])
        self.assertEqual(BASE[2], [0,0,1,3,0,0])
        self.assertEqual(BASE[4], [0,1,0,0,0,4])

    def test_rank_and_consistency(self):
        self.assertEqual([diagnose(r, d)[:2] for _,r,d in cases()],
                         [(6,"unique"),(5,"underdetermined"),(5,"underdetermined"),
                          (6,"unique"),(6,"incompatible")])

    def test_yaw_and_target_independent_hand(self):
        p = diagnose(BASE, OFF)[2]
        self.assertEqual(p, (0,0,0,0,0,Q(1,40)))
        self.assertEqual(transferred_y(8,p), Q(1,5))
        self.assertEqual(transferred_y(-8,p), -Q(1,5))

    def test_reseat_and_constant_offset_are_distinct(self):
        v1 = diagnose(BASE, OFF)[2]
        v2 = diagnose(BASE, [0,0,0,0,-Q(1,10),0])[2]
        v3 = diagnose(BASE, [0,0,0,Q(1,10),Q(1,10),0])[2]
        self.assertEqual(transferred_y(8,v1)-transferred_y(8,v2), Q(2,5))
        self.assertEqual(v3[5], 0)
        self.assertEqual(transferred_y(8,v3), Q(1,10))

    def test_explicit_null(self):
        for r in BASE[:-1]:
            self.assertEqual(r[0], 0)
        for r in BASE[:2]+[row((2,0,0),Z)]+BASE[3:]:
            self.assertEqual(r[3], 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, rows, offs in cases():
            rank, state, p = diagnose(rows, offs)
            print(f"{name:24} rank={rank} {state} y_at_8="
                  f"{transferred_y(8,p) if p is not None else '-'}")
    else:
        raise SystemExit("usage: datum_paper.py [--test]")
