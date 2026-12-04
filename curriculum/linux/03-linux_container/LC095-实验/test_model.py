from itertools import permutations, product
import unittest

from model import evaluate, fixture


class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.x = fixture()

    def check(self, rows=None, end=18, budget=8):
        x = self.x
        return evaluate(x["observations"] if rows is None else rows, x["target"], 4, end, budget)

    def test_reference(self):
        rows = self.x["observations"]
        for end, mask in product(range(5, 19), range(64)):
            subset = [r for i, r in enumerate(rows) if mask & (1 << i)]
            witnesses = [(rows[i]["kind"], rows[i]["at"], i) for i in (0, 1, 2, 4, 5)]
            missing = [k for k, at, i in witnesses if not (at < end and mask & (1 << i))]
            expected = ("missing", missing[0], None) if missing else ("on-time", None, 7)
            self.assertEqual(self.check(subset, end)[:3], expected)

    def test_permutations(self):
        rows = self.x["observations"]
        expected = self.check()
        self.assertEqual(expected[:3], ("on-time", None, 7))
        self.assertEqual(expected[4], ["d"])
        for order in permutations(rows):
            self.assertEqual(self.check(order), expected)

    def test_mutations(self):
        a, b, c, d, e, f = self.x["observations"]
        self.assertEqual(self.check(end=11)[:3], ("missing", "effects", None))
        self.assertEqual(self.check(end=12, budget=7)[:3], ("on-time", None, 7))
        self.assertEqual(self.check(end=12, budget=6)[:3], ("late", None, 7))
        self.assertEqual(self.check([a, b, c, d, f])[:3], ("missing", "business", None))
        self.assertEqual(self.check([a, b, c, d, e, dict(f, ok=False)])[:3], ("negative", "effects", None))
        self.assertEqual(self.check([a, b, c, d, e, dict(f, at=10)])[:3], ("out-of-order", "effects", None))
        self.assertEqual(self.check([a, b, c, d, e, f, dict(f, id="g")])[:3], ("ambiguous", "effects", None))
        self.assertEqual(self.check([a, b, c, d, e, dict(f, key=["atlas","uid-new","desired-4","authority-1"])])[:3],
                         ("missing", "effects", None))
        with self.assertRaises(ValueError):
            self.check([a, a])
        with self.assertRaises(ValueError):
            self.check([dict(a, ok=1)])


if __name__ == "__main__":
    unittest.main()
