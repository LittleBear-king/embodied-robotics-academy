import unittest
from itertools import product
from lineage import Row, scope, CARDS

class Lineage(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(CARDS), 10)
        self.assertEqual(len({r.unit for r in CARDS}), 10)

    def test_known_ids(self):
        self.assertEqual(scope(CARDS, "A", "x"), (
            ("01", "02"), ("05", "06", "07", "08", "10"), ("03", "04", "09")))
        self.assertEqual(scope(CARDS, "B", "y"), (
            ("07", "08"), ("01", "02", "03", "04", "05", "06"), ("09", "10")))

    def test_unknown_truth_table(self):
        expected = ("yes", "no", "unknown", "no", "no", "no", "unknown", "no", "unknown")
        for i, (lot, cfg) in enumerate(product(("A", "B", None), ("x", "y", None))):
            result = scope([Row("U", lot, cfg)], "A", "x")
            j = ("yes", "no", "unknown").index(expected[i])
            self.assertEqual(result[j], ("U",))

    def test_conflicting_and_repeated(self):
        with self.assertRaises(ValueError):
            scope([Row("U", "A", "x"), Row("U", "B", "x")], "A", "x")
        self.assertEqual(scope(CARDS * 2, "A", "x"), scope(reversed(CARDS), "A", "x"))

    def test_input(self):
        with self.assertRaises(ValueError):
            scope([Row("U", "UNKNOWN", "x")], "A", "x")
        with self.assertRaises(ValueError):
            scope(CARDS, None, "x")
