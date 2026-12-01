"""Exact rational batch experiment on a synthetic 1-D chain, no I/O."""
from fractions import Fraction as Q
from itertools import accumulate
import sys
import unittest

TRUTH = (Q(0), Q(1), Q(2), Q(3))
N = 3
TARGET = Q(0)
HELD_OUT = (TRUTH[0], TRUTH[3])


def solve(weight=Q(0), target=TARGET, huber=None):
    if weight < 0 or (huber is not None and huber <= 0):
        raise ValueError("invalid synthetic loss")
    delta = (1 + weight*target)/(1 + N*weight)
    if huber is not None and abs(N*delta-target) > huber:
        direction = 1 if N*delta > target else -1
        delta = 1 - direction*weight*huber
    return tuple(accumulate([Q(0)]+[delta]*N))


def edges(positions, target=TARGET):
    return tuple(v-u-1 for u, v in zip(positions, positions[1:])), positions[-1]-positions[0]-target


def rejected_by_holdout(target):
    return abs((HELD_OUT[1]-HELD_OUT[0])-target) > Q(1, 2)


def gauge_aligned_mae(positions):
    return sum(abs((p-positions[0])-t) for p, t in zip(positions, TRUTH))/len(TRUTH)


class Test(unittest.TestCase):
    def test_high_weight_warps_all_three_independent_edges(self):
        p = solve(Q(16))
        self.assertEqual(p, (Q(0), Q(1,49), Q(2,49), Q(3,49)))
        odom, loop = edges(p)
        self.assertEqual(odom, (Q(-48,49),)*3)
        self.assertEqual(loop, Q(3,49))
        self.assertEqual(sum(odom)+3, loop)
        self.assertEqual(gauge_aligned_mae(p), Q(72,49))

    def test_switch_out_and_recompute_from_inputs(self):
        self.assertTrue(rejected_by_holdout(Q(0)))
        self.assertFalse(rejected_by_holdout(Q(3)))
        self.assertEqual(solve(), TRUTH)
        self.assertEqual(solve(Q(16), Q(3)), TRUTH)

    def test_huber_and_scale_interaction(self):
        p = solve(Q(1), huber=Q(1,4))
        self.assertEqual(p, (Q(0), Q(3,4), Q(3,2), Q(9,4)))
        odom, loop = edges(p)
        self.assertGreater(loop, Q(1,4))
        self.assertEqual(odom[0] + Q(1,4), 0)
        self.assertEqual(solve(Q(16), huber=Q(1,4)), solve(Q(16)))
        self.assertEqual(gauge_aligned_mae(p), Q(3,8))

    def test_anchor_shift_does_not_remove_shape_distortion(self):
        p = solve(Q(16))
        shifted = tuple(x+7 for x in p)
        self.assertEqual(edges(p), edges(shifted))
        self.assertEqual(gauge_aligned_mae(p), gauge_aligned_mae(shifted))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, p in (
            ("high-quadratic", solve(Q(16))),
            ("high-huber", solve(Q(16), huber=Q(1,4))),
            ("capped-huber", solve(Q(1), huber=Q(1,4))),
            ("exclude-and-rebuild", solve()),
        ):
            print(name, p, edges(p), "alignment-mae", gauge_aligned_mae(p))
