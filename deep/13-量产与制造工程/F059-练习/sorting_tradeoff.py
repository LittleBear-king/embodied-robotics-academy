"""Offline fictional inspection table; not a quality policy or disposition."""
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Bin:
    score: int
    bad: int
    good: int


DATA = (Bin(1, 1, 11), Bin(2, 3, 5), Bin(3, 5, 2))


def confusion(reject_from):
    tp = sum(b.bad for b in DATA if b.score >= reject_from)
    fp = sum(b.good for b in DATA if b.score >= reject_from)
    fn = sum(b.bad for b in DATA if b.score < reject_from)
    tn = sum(b.good for b in DATA if b.score < reject_from)
    return tp, fp, fn, tn


def choose(fp_cost, fn_cost):
    options = {t: confusion(t)[1]*fp_cost+confusion(t)[2]*fn_cost for t in (1, 2, 3, 4)}
    lowest = min(options.values())
    return tuple(t for t, cost in options.items() if lowest == cost), lowest


def review_middle(fp_cost, fn_cost, review_cost, maximum=8):
    low, middle, high = DATA
    reviewed = middle.bad + middle.good
    if reviewed > maximum:
        return "training-review-over-budget", None
    score = high.good*fp_cost+low.bad*fn_cost+reviewed*review_cost
    return "training-perfect-review-assumption", score


class Test(unittest.TestCase):
    def test_manual_cells_and_conservation(self):
        self.assertEqual([confusion(t) for t in (1, 2, 3, 4)],
                         [(9, 18, 0, 0), (8, 7, 1, 11), (5, 2, 4, 16), (0, 0, 9, 18)])
        for t in (1, 2, 3, 4):
            self.assertEqual(sum(confusion(t)), 27)

    def test_unequal_costs_shift_best_threshold(self):
        self.assertEqual(choose(1, 1), ((3,), 6))
        self.assertEqual(choose(1, 8), ((2,), 15))
        self.assertEqual(choose(5, 1), ((4,), 9))

    def test_tie_is_returned_without_arbitrary_choice(self):
        self.assertEqual(choose(3, 5), ((2, 3), 26))

    def test_review_cost_and_capacity(self):
        self.assertEqual(review_middle(1, 1, Q(1, 4)), ("training-perfect-review-assumption", 5))
        self.assertEqual(review_middle(1, 1, Q(1, 4), maximum=7), ("training-review-over-budget", None))
        self.assertEqual(review_middle(1, 1, Q(1, 2)), ("training-perfect-review-assumption", 7))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for t in (1, 2, 3, 4):
            print("threshold", t, "TP FP FN TN", confusion(t))
        for weights in ((1, 1), (1, 8), (5, 1)):
            print("fp/fn cost", weights, "best", choose(*weights))
        print("review", review_middle(1, 1, Q(1, 4)))
