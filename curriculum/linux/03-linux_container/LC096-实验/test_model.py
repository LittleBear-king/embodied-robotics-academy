import unittest
from itertools import permutations, product

from model import evaluate, fixture


class TestOffline(unittest.TestCase):
    def setUp(self):
        self.f = fixture()
        self.a, self.b, self.c, self.d, self.e = self.f["rows"]

    def check(self, rows, end=20, age=4):
        return evaluate(rows, self.f["target"], end, age)

    def test_reference_grid(self):
        base = self.f["rows"]
        for mask, end, age in product(range(32), range(16, 23), range(8)):
            flags = [bool(mask & (1 << i)) for i in range(5)]
            a, b, c, d, e = flags
            expected = {}
            for ch, cond, event, ident, val in (
                ("runtime", a and 17 < end, 16, "a", "yes"),
                ("business", c and 20 < end, 18, "c", "yes"),
                ("route", (e and 19 < end) or (b and 18 < end),
                 17 if e and 19 < end else 15, "e" if e and 19 < end else "b",
                 "no" if e and 19 < end else "yes")):
                expected[ch] = (("stale" if end - event > age else val, [ident], end - event)
                                if cond else ("missing", [], None))
            included = [r for i, r in enumerate(base) if flags[i]]
            self.assertEqual(self.check(included, end, age)[0], expected)

    def test_order(self):
        want = self.check(self.f["rows"])
        self.assertEqual(want, ({"runtime": ("yes", ["a"], 4), "route": ("no", ["e"], 3),
                                 "business": ("missing", [], None)}, ["d"], ["c"]))
        for rows in permutations(self.f["rows"]):
            self.assertEqual(self.check(rows), want)

    def test_mutations(self):
        a, b, c, d, e = self.f["rows"]
        self.assertEqual(self.check([b])[0]["route"], ("stale", ["b"], 5))
        self.assertEqual(self.check([dict(a, value="unknown")])[0]["runtime"], ("unknown", ["a"], 4))
        self.assertEqual(self.check([a, dict(a, id="z")])[0]["runtime"], ("yes", ["a", "z"], 4))
        self.assertEqual(self.check([a, dict(a, id="z", value="no")])[0]["runtime"], ("conflict", ["a", "z"], 4))
        self.assertEqual(self.check([e, dict(b, seen=19)])[0]["route"], ("no", ["e"], 3))
        self.assertEqual(self.check([c], 21)[0]["business"], ("yes", ["c"], 3))
        self.assertEqual(self.check([d])[1], ["d"])
        with self.assertRaises(ValueError):
            self.check([dict(a, event=18)])
        with self.assertRaises(ValueError):
            self.check([a, a])
        with self.assertRaises(ValueError):
            self.check([dict(a, seen=True)])


if __name__ == "__main__":
    unittest.main()
