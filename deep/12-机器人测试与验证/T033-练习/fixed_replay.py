"""Offline signed 16-bit format demonstration (scale 256). No control output."""
from fractions import Fraction as F
import sys
import unittest

LO, HI, SCALE = -32768, 32767, 256
STAGES = ("wide", "scaled", "biased", "stored")
POLICIES = ("approved", "float_wide", "toward_zero", "early_clip", "final_wrap")


def clip(x):
    return min(HI, max(LO, x))


def half_away(z):
    sign = -1 if z < 0 else 1
    q, r = divmod(abs(z), SCALE)
    return sign * (q + (2*r >= SCALE))


def replay(a, b, c, policy="approved"):
    if any(type(x) is not int or not LO <= x <= HI for x in (a, b, c)):
        raise ValueError("expected three signed 16-bit raw integers")
    if policy not in POLICIES:
        raise ValueError("unknown numeric policy")
    exact = a*b
    if policy == "float_wide":
        # Same units as integer stage receipts; fractions give an exact ideal.
        scaled = F(exact, SCALE)
        return dict(zip(STAGES, (exact, scaled, scaled+c, scaled+c)))
    wide = clip(exact) if policy == "early_clip" else exact
    scaled = (abs(wide)//SCALE * (-1 if wide < 0 else 1)
              if policy == "toward_zero" else half_away(wide))
    biased = scaled + c
    stored = (biased - LO) % (HI - LO + 1) + LO if policy == "final_wrap" else clip(biased)
    return dict(zip(STAGES, (wide, scaled, biased, stored)))


def first_diff(expected, candidate):
    return next((stage for stage in STAGES if expected[stage] != candidate[stage]), None)


class Tests(unittest.TestCase):
    def test_rounding_ties_both_signs(self):
        for n, goal in ((127, 0), (128, 1), (129, 1),
                        (-127, 0), (-128, -1), (-129, -1), (384, 2), (-384, -2)):
            self.assertEqual(half_away(n), goal)
        self.assertEqual(first_diff(replay(-3, 128, 1),
                                    replay(-3, 128, 1, "toward_zero")), "scaled")

    def test_saturation_and_first_step(self):
        x = replay(30_000, 512, -200)
        self.assertEqual(tuple(x.values()), (15_360_000, 60_000, 59_800, 32767))
        for mode, step in (("early_clip", "wide"), ("final_wrap", "stored"),
                           ("float_wide", "stored")):
            self.assertEqual(first_diff(x, replay(30_000, 512, -200, mode)), step)
        self.assertEqual(replay(30_000, 512, -200, "final_wrap")["stored"], -5736)

    def test_negative_saturation(self):
        self.assertEqual(replay(-30000, 512, 200)["stored"], LO)

    def test_different_order_changes_by_one(self):
        x = replay(-3, 128, 1)
        self.assertEqual(x["stored"], -1)
        self.assertEqual(half_away(-3*128 + 256), -1)
        self.assertEqual(replay(3, 128, -2)["stored"], 0)
        self.assertEqual(half_away(3*128 - 2*256), -1)

    def test_independent_fraction_oracle(self):
        for a in (-32768, -301, -3, 0, 1, 30001, 32767):
            for b in (-32768, -257, 128, 255, 256, 32767):
                for c in (-32768, -1, 0, 1, 32767):
                    exact = F(a*b, SCALE)
                    integer, err = divmod(abs(exact), 1)
                    picked = integer + (err >= F(1, 2))
                    if exact < 0:
                        picked = -picked
                    expected = sorted((LO, HI, picked+c))[1]
                    observed = replay(a, b, c)
                    self.assertEqual(observed["stored"], expected)
                    self.assertLessEqual(abs(observed["scaled"]-exact), F(1, 2))

    def test_rejects_invalid_input(self):
        for bad in (True, 1.0, "1", LO-1, HI+1):
            with self.assertRaises(ValueError):
                replay(bad, 1, 1)


def demo():
    print("Synthetic integer-stage receipts, not a target measurement")
    for values, mode in (((-3, 128, 1), "toward_zero"),
                         ((30000, 512, -200), "early_clip"),
                         ((30000, 512, -200), "final_wrap"),
                         ((30000, 512, -200), "float_wide")):
        base, trial = replay(*values), replay(*values, mode)
        print(values, mode, first_diff(base, trial), tuple(base.values()), tuple(trial.values()))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
