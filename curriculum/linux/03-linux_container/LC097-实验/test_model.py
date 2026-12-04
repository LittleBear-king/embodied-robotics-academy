from itertools import product
import unittest

from model import compare, fixture


class TestCompare(unittest.TestCase):
    def test_main(self):
        f = fixture()
        want = {"verdict": "reject", "pairs": {
            "plain": ("within", -3), "peak": ("slowdown", 3), "tail": ("within", -3),
            "edge": ("within", 2), "bad": ("functional-regression", None),
            "missing": ("unpaired", None), "shift": ("unpaired", None)},
            "foreign": [("shift", "B", "dry-warm")]}
        self.assertEqual(compare(**f), want)
        self.assertEqual(compare(**dict(f, rows=f["rows"][::-1])), want)
        self.assertEqual(sum(t for _, t in want["pairs"].values() if t is not None), -1)

    def test_grid(self):
        levels = (None, ("fail", None), ("pass", 0), ("pass", 1), ("pass", 2), ("pass", 3))
        for i, j, budget, ctx in product(range(6), range(6), range(4), ("x", "y")):
            rows = [["c", v, c, *levels[k]] for v, c, k in (("a", "x", i), ("b", ctx, j)) if k]
            if ctx != "x" or min(i, j) == 0:
                answer = ("unpaired", None)
            elif i == 1:
                answer = ("baseline-failed", None)
            elif j == 1:
                answer = ("functional-regression", None)
            elif j > i + budget:
                answer = ("slowdown", j - i)
            else:
                answer = ("within", j - i)
            v = {"unpaired": "incomplete", "baseline-failed": "incomplete", "within": "accept"}.get(answer[0], "reject")
            for order in (rows, rows[::-1]):
                r = compare(["c"], order, "a", "b", "x", budget)
                self.assertEqual((r["pairs"]["c"], r["verdict"]), (answer, v))

    def test_invalid(self):
        f = fixture()
        with self.assertRaises(ValueError):
            compare(**dict(f, rows=f["rows"] + f["rows"][:1]))
        with self.assertRaises(ValueError):
            compare(**dict(f, rows=[["plain", "B", "dry-cold", "fail", 0]]))
        with self.assertRaises(ValueError):
            compare(**dict(f, rows=[["plain", "B", "dry-cold", "pass", True]]))
        with self.assertRaises(ValueError):
            compare(**dict(f, rows=[["unplanned", "B", "dry-cold", "pass", 1]]))
