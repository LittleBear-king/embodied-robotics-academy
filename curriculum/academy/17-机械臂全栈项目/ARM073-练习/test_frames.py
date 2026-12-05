from itertools import combinations, product
import unittest
from paper_frames import I, ZERO, RX, RY, RZ, join, observe_on, observe_off, pair, cube_rotations

BASIS = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
X = (RZ, (2, -1, 1))
Y = (RY, (3, 2, -1))
HANDS = ((I, ZERO), (RX, (1, 2, 1)), (RY, (0, -2, 3)))


def point_step(t, p):
    r, v = t
    return tuple(row[0]*p[0]+row[1]*p[1]+row[2]*p[2]+b for row, b in zip(r, v))


class PaperHandEye(unittest.TestCase):
    def test_absolute_chain_independent_landmarks(self):
        n = 0
        for g, r, x, t, y, p in product(HANDS, (I, RX, RZ), ((0, 0, 0), (1, -2, 3)),
                                         (I, RY), ((0, 0, 0), (2, 1, -1)), BASIS):
            hand_eye, other = (r, x), (t, y)
            vo = observe_on(g, hand_eye, other)
            vf = observe_off(g, other, hand_eye)
            self.assertEqual(point_step(g, point_step(hand_eye, point_step(vo, p))),
                             point_step(other, p))
            self.assertEqual(point_step(other, point_step(vf, p)),
                             point_step(g, point_step(hand_eye, p)))
            n += 1
        self.assertEqual(n, 288)

    def test_relative_chains_and_layout_not_interchangeable(self):
        for i, j in combinations(HANDS, 2):
            for mode, observer in (("on", observe_on), ("off", observe_off)):
                vi, vj = (observer(p, X, Y) if mode == "on" else observer(p, Y, X)
                          for p in (i, j))
                a, b = pair(i, j, vi, vj, mode)
                for p in BASIS:
                    self.assertEqual(point_step(a, point_step(X, p)),
                                     point_step(X, point_step(b, p)))
        i, j = HANDS[:2]
        v, w = observe_on(i, X, Y), observe_on(j, X, Y)
        a, wrong = pair(i, j, v, w, "off")
        self.assertNotEqual(join(a, X), join(X, wrong))

    def test_finite_centralizer_and_translation_nullspace(self):
        axes = [(RX, ZERO), (RY, ZERO)]
        possible = [(r, ZERO) for r in cube_rotations()]
        self.assertEqual(len(possible), 24)
        commute = lambda t, q: join(t, q) == join(q, t)
        self.assertEqual([t for t in possible if all(commute(t, a) for a in axes)],
                         [(I, ZERO)])
        self.assertEqual(sum(commute(t, axes[0]) for t in possible), 4)
        candidates = [(I, x) for x in product((-1, 0, 1), repeat=3)]
        self.assertEqual(sum(commute(t, axes[0]) for t in candidates), 3)
        self.assertEqual(sum(all(commute(t, a) for a in axes) for t in candidates), 1)

    def test_guard(self):
        with self.assertRaises(ValueError):
            pair(HANDS[0], HANDS[1], X, Y, "other")
