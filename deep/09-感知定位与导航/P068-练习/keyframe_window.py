"""Exact offline scalar keyframe window; nothing from cameras or devices."""
from fractions import Fraction as Q
import sys
import unittest

HELD_OUT = (Q(12, 5), Q(18, 5))  # independent of all estimator coefficients


def full():
    return (Q(5, 4), Q(5, 2), Q(15, 4))


def restore_eliminated(x2):
    # d/dx1 [ (x1-1)^2 + (x2-x1-1)^2 ] = 4*x1-2*x2.
    return x2/2


def reduced_from_boundary(w):
    # retained goal: w*(x2-2)^2 + (x3-x2-1)^2 + (x3-4)^2
    x2 = (4*w+3)/(1+2*w)
    x3 = (x2+5)/2
    return x2, x3


METHODS = {
    "batch": (3, 6, full()[1:], "all four original factors"),
    "drop-boundary": (2, 3, reduced_from_boundary(Q(0)), "removed two historical factors"),
    "freeze-old": (2, 4, reduced_from_boundary(Q(1)), "converted two factors to overconfident boundary"),
    "marginalize-old": (2, 4, reduced_from_boundary(Q(1, 2)), "kept joint quadratic history; no raw old residuals"),
}


def historical_cost(x1, x2):
    return (x1-1)**2+(x2-x1-1)**2


def holdout_mae(window):
    return sum(abs(a-b) for a, b in zip(window, HELD_OUT))/2


class Test(unittest.TestCase):
    def test_schur_prior_exact_at_three_probes(self):
        for x2 in (Q(0), Q(2), Q(7, 2)):
            best = restore_eliminated(x2)
            self.assertEqual(historical_cost(best, x2), (x2-2)**2/2)
            self.assertEqual(historical_cost(best+1, x2), historical_cost(best, x2)+2)

    def test_marginal_window_equals_independent_batch(self):
        x1, x2, x3 = full()
        residuals = (x1-1, x2-x1-1, x3-x2-1, x3-4)
        self.assertEqual(residuals, (Q(1,4), Q(1,4), Q(1,4), Q(-1,4)))
        self.assertEqual(reduced_from_boundary(Q(1, 2)), (x2, x3))
        self.assertEqual(restore_eliminated(x2), x1)

    def test_drop_freeze_are_not_equivalent(self):
        self.assertEqual(reduced_from_boundary(Q(0)), (Q(3), Q(4)))
        self.assertEqual(reduced_from_boundary(Q(1)), (Q(7,3), Q(11,3)))
        self.assertEqual(holdout_mae(full()[1:]), Q(1,8))
        self.assertEqual(holdout_mae(reduced_from_boundary(Q(0))), Q(1,2))
        self.assertEqual(holdout_mae(reduced_from_boundary(Q(1))), Q(1,15))

    def test_counted_slots_are_not_byte_or_runtime_measurements(self):
        self.assertEqual([(m[0], m[1]) for m in METHODS.values()],
                         [(3, 6), (2, 3), (2, 4), (2, 4)])


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, (variables, slots, output, note) in METHODS.items():
            print(name, "states", variables, "jacobian-slots", slots, "toy-double-bytes", 8*(variables+slots),
                  "output", output, "held-out-mae", holdout_mae(output), note)
