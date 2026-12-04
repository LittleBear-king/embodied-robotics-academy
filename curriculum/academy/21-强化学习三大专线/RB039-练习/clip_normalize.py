"""Exact paper reward transforms and two ledgers; all inputs synthetic."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def clip(x, bound):
    return max(-bound, min(bound, x))


def replay(values, scale, pre, post, order):
    if type(scale) is not int or scale <= 0:
        raise ValueError("bad scale")
    if any(type(n) is not int or n <= 0 for n in (pre, post)):
        raise ValueError("bad bound")
    if order not in ("clip_first", "normalize_first"):
        raise ValueError("unknown order")
    if not values or any(type(x) is not int for x in values):
        raise ValueError("bad trace")
    out = tuple(F(clip(v, pre), scale) if order == "clip_first"
                else clip(F(v, scale), post) for v in values)
    bound = F(pre) if order == "clip_first" else F(post * scale)
    return sum(values), sum(out), sum(abs(v) > bound for v in values), out


def report():
    a = (10, -4)
    b = (2, 2)
    def entry(values, scale, pre=3, post=3, order="clip_first"):
        raw, total, count, out = replay(values, scale, pre, post, order)
        return {"raw": raw, "adjusted": str(total), "changed": count,
                "samples": list(map(str, out))}
    return {"version": "paper-transform-v1", "raw_unit": "reward",
            "transformed_unit": "1", "scale_unit": "reward",
            "preset": {"scale": 2, "raw_bound": 3, "normalized_bound": 3},
            "A_clip_first": entry(a, 2), "B_clip_first": entry(b, 2),
            "A_normalize_first": entry(a, 2, order="normalize_first"),
            "A_matched_raw_bound": entry(a, 2, pre=6),
            "same_raw_different_scale": [entry((2,), s) for s in (2, 4)]}


class Verification(unittest.TestCase):
    def test_ranking_reversal(self):
        a = replay((10, -4), 2, 3, 3, "clip_first")
        b = replay((2, 2), 2, 3, 3, "clip_first")
        self.assertEqual(a, (6, 0, 2, (F(3, 2), F(-3, 2))))
        self.assertEqual(b, (4, 2, 0, (1, 1)))

    def test_order_and_bound_conversion(self):
        a = replay((10, -4), 2, 3, 3, "normalize_first")
        self.assertEqual(a, (6, 1, 1, (3, -2)))
        self.assertEqual(a, replay((10, -4), 2, 6, 3, "clip_first"))

    def test_identity_at_exact_bound(self):
        a = replay((-3, 0, 3), 2, 3, 3, "clip_first")
        self.assertEqual(a, (0, 0, 0, (F(-3, 2), 0, F(3, 2))))
        self.assertEqual(replay((-200, -3), 2, 3, 3, "clip_first")[3], (F(-3, 2),)*2)

    def test_comparison_requires_same_scale(self):
        self.assertEqual(replay((2,), 2, 3, 3, "clip_first")[1], 1)
        self.assertEqual(replay((2,), 4, 3, 3, "clip_first")[1], F(1, 2))

    def test_bad_contract(self):
        for x, s, p, q, o in [((), 2, 3, 3, "clip_first"),
                               ((None,), 2, 3, 3, "clip_first"),
                               ((True,), 2, 3, 3, "clip_first"),
                               ((1,), 0, 3, 3, "clip_first"),
                               ((1,), 2, -3, 3, "clip_first"),
                               ((1,), 2, 3, 0, "clip_first"),
                               ((1,), 2, 3, 3, "auto")]:
            with self.assertRaises(ValueError):
                replay(x, s, p, q, o)

    def test_independent_survival_grid(self):
        # Count signed integer layers below the raw threshold, not min/max.
        for x, y, s, b in product(range(-8, 9), range(-8, 9), range(1, 5), range(1, 5)):
            vals = (x, y)
            expected = tuple(F(sum((v > 0) - (v < 0) for k in range(1, s*b+1)
                                   if abs(v) >= k), s) for v in vals)
            record = (x+y, sum(expected), sum(abs(v) > s*b for v in vals), expected)
            self.assertEqual(replay(vals, s, s*b, b, "clip_first"), record)
            self.assertEqual(replay(vals, s, 1, b, "normalize_first"), record)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
