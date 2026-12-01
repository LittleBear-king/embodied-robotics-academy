"""Offline synthetic translation-only loop candidates; no camera or deployment."""
from dataclasses import dataclass, replace
from itertools import combinations
import sys
import unittest


@dataclass(frozen=True)
class Candidate:
    score: int
    training: tuple
    holdout: tuple


TRAIN = (((-1, 0), (2, -2)), ((2, 0), (5, -2)),
         ((0, 3), (3, 1)), ((-2, 2), (20, 20)))
HOLD = (((4, 3), (7, 1)), ((1, -2), (4, -4)))
TRUE = Candidate(86, TRAIN, HOLD)
ALIAS = Candidate(99, TRAIN, (((4, 3), (7, 1)), ((1, -2), (4, -3))))
COLLINEAR = Candidate(94, (((-1, 0), (2, -2)), ((0, 0), (3, -2)),
                          ((1, 0), (4, -2))), HOLD)


def displacement(pair):
    (x, y), (u, v) = pair
    return u-x, v-y


def determinant(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def verify(c):
    if c.score < 80:
        return "not_proposed", None
    train_ids = {p[0] for p in c.training}
    hold_ids = {p[0] for p in c.holdout}
    if len(train_ids) != len(c.training) or len(hold_ids) != len(c.holdout) or train_ids & hold_ids:
        return "split_not_distinct", None
    groups = {}
    for pair in c.training:
        groups.setdefault(displacement(pair), []).append(pair)
    if not groups:
        return "insufficient_training", None
    shift, inliers = max(groups.items(), key=lambda item: len(item[1]))
    if len(inliers) < 3 or sum(len(g) == len(inliers) for g in groups.values()) != 1:
        return "insufficient_training", None
    if not any(determinant(a[0], b[0], c[0]) for a, b, c in combinations(inliers, 3)):
        return "spread_insufficient", shift
    if len(c.holdout) < 2:
        return "missing_holdout", shift
    if any(displacement(pair) != shift for pair in c.holdout):
        return "holdout_conflict", shift
    return "synthetic_geometry_consistent", shift


class Test(unittest.TestCase):
    def test_true_manual_shift_two_separate_pairs(self):
        self.assertEqual(verify(TRUE), ("synthetic_geometry_consistent", (3, -2)))
        self.assertEqual(determinant((-1, 0), (2, 0), (0, 3)), 9)

    def test_retrieval_order_not_geometry(self):
        self.assertGreater(ALIAS.score, TRUE.score)
        self.assertEqual(verify(ALIAS), ("holdout_conflict", (3, -2)))
        self.assertEqual(verify(replace(TRUE, score=79)), ("not_proposed", None))

    def test_collinear_and_returned_state(self):
        self.assertEqual(verify(COLLINEAR), ("spread_insufficient", (3, -2)))
        self.assertEqual(verify(replace(TRUE, holdout=())), ("missing_holdout", (3, -2)))

    def test_leakage_and_consensus_tie(self):
        self.assertEqual(verify(replace(TRUE, holdout=(TRUE.training[0], HOLD[0]))),
                         ("split_not_distinct", None))
        other = (((9, 0), (9, 0)), ((10, 0), (10, 0)), ((10, 1), (10, 1)))
        self.assertEqual(verify(replace(TRUE, training=TRAIN[:3]+other)),
                         ("insufficient_training", None))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, candidate in (("appearance-alias", ALIAS), ("degenerate", COLLINEAR), ("true", TRUE)):
            print(name, candidate.score, verify(candidate))
