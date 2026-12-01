"""Deterministic synthetic patches. Standard library only."""
import math
import sys
import unittest


def patch(kind, base=0, gain=1):
    functions = {
        "flat": lambda x, y: 0,
        "edge": lambda x, y: 4 * (x >= 0),
        "corner": lambda x, y: 4 * (x >= 0 and y >= 0),
        "diagonal_ramp": lambda x, y: x + y,
        "texture": lambda x, y: (x + y) % 2,
    }
    f = functions[kind]
    return [[base + gain*f(x,y) for x in range(-2,3)] for y in range(-2,3)]


def tensor(a):
    # Common inner window. One-step forward difference, no padding.
    u = v = w = 0
    for y in range(len(a)-1):
        for x in range(len(a[0])-1):
            dx = a[y][x+1]-a[y][x]
            dy = a[y+1][x]-a[y][x]
            u += dx*dx
            v += dx*dy
            w += dy*dy
    return u,v,w


def eigen(m):
    a,b,c=m
    width=math.hypot(a-c, 2*b)
    return ((a+c-width)/2, (a+c+width)/2)


def category(lam):
    low, high = lam
    # Deliberately arbitrary energy scale, not a deployment threshold.
    if high < 8:
        return "flat_or_weak"
    if low < 8:
        return "edge_like"
    return "two_direction"


class Test(unittest.TestCase):
    def test_hand_matrices(self):
        expected = {"flat": (0,0,0), "edge": (64,0,0), "corner": (32,0,32),
                    "diagonal_ramp": (16,16,16), "texture": (16,16,16)}
        for k, m in expected.items():
            self.assertEqual(tensor(patch(k)), m, k)

    def test_energy_from_raw_shifts(self):
        a = patch("diagonal_ramp")
        e_x = sum((a[y][x+1]-a[y][x])**2 for y in range(4) for x in range(4))
        # For an exact planar ramp, diagonal difference equals dx+dy.
        e_xy = sum((a[y+1][x+1]-a[y][x])**2 for y in range(4) for x in range(4))
        self.assertEqual((e_x, e_xy), (16, 64))
        self.assertEqual(eigen(tensor(a)), (0,32))

    def test_eigen_identity(self):
        m = (9, 2, 4)
        a,b = eigen(m)
        self.assertAlmostEqual(a+b, 13)
        self.assertAlmostEqual(a*b, 32)
        self.assertLessEqual(a,b)

    def test_additive_brightness_and_gain(self):
        m = tensor(patch("corner"))
        self.assertEqual(tensor(patch("corner", base=101)), m)
        self.assertEqual(tensor(patch("corner", gain=3)), tuple(9*x for x in m))
        self.assertEqual(category(eigen(tensor(patch("corner", gain=.25)))),
                         "flat_or_weak")

    def test_axis_swap(self):
        a=patch("edge")
        b=list(zip(*a))
        self.assertEqual(tensor(b), (0,0,64))
        self.assertEqual(eigen(tensor(b)), eigen(tensor(a)))

    def test_teaching_classes(self):
        self.assertEqual([category(eigen(tensor(patch(k)))) for k in
                          ("flat","edge","corner","diagonal_ramp","texture")],
                         ["flat_or_weak","edge_like","two_direction","edge_like","edge_like"])


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for k in ("flat","edge","corner","diagonal_ramp","texture"):
            m=tensor(patch(k))
            lam=eigen(m)
            print(k, m, lam, category(lam))
    else:
        raise SystemExit("usage: local_gradient.py [--test]")
