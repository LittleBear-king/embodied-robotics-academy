from itertools import product
from unittest import TestCase

from phase import Edge, edge_pair, classify, unique_mode


class PhasePaper(TestCase):
    def test_primary_truth_table(self):
        expected = [
            (Edge("rising", "sample"), Edge("falling", "prepare")),
            (Edge("rising", "prepare"), Edge("falling", "sample")),
            (Edge("falling", "sample"), Edge("rising", "prepare")),
            (Edge("falling", "prepare"), Edge("rising", "sample")),
        ]
        self.assertEqual([edge_pair(p, q) for p, q in product((0, 1), repeat=2)], expected)

    def test_closed_window_independent_grid(self):
        for a, b, x, y, s, h in product(range(4), range(4), range(4), range(4), range(2), range(2)):
            if a > b or x > y:
                continue
            points = {all(a <= t <= b for t in range(e-s, e+h+1))
                      for e in range(x, y+1)}
            expected = {frozenset((True,)): "covered",
                        frozenset((False,)): "outside",
                        frozenset((True, False)): "undetermined"}
            self.assertEqual(classify((a, b), (x, y), s, h), expected[frozenset(points)])

    def test_identifiability(self):
        self.assertEqual(unique_mode(0, "falling"), (0, 1))
        self.assertEqual(unique_mode(1, "falling"), (1, 0))
        self.assertIsNone(unique_mode(None, "falling"))
        self.assertIsNone(unique_mode(1, None))

    def test_validation(self):
        for p, q in [(2, 0), (0, -1), (True, 0)]:
            with self.assertRaises(ValueError):
                edge_pair(p, q)
        for stable, event, su, hold in [((2, 1), (0, 1), 0, 0),
                                        ((0, 1), (0, 1), -1, 0)]:
            with self.assertRaises(ValueError):
                classify(stable, event, su, hold)
