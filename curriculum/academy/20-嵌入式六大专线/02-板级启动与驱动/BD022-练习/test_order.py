import itertools
import unittest

from order import STAGES, order, assess


class ClockReview(unittest.TestCase):
    def setUp(self):
        self.rows = tuple(("r", s, lo, hi) for s, (lo, hi) in zip(STAGES, ((0, 1), (2, 3), (5, 6), (7, 8))))

    def test_oracle(self):
        intervals = list(itertools.combinations_with_replacement(range(7), 2))
        for left, right in itertools.product(intervals, repeat=2):
            pairs = [(a, b) for a in range(left[0], left[1]+1) for b in range(right[0], right[1]+1)]
            possible = {a < b for a, b in pairs}
            expected = {frozenset({True}): "before", frozenset({False}): "excluded",
                        frozenset({True, False}): "uncertain"}[frozenset(possible)]
            self.assertEqual(order(left, right), expected)

    def test_permutations(self):
        for cards in itertools.permutations(self.rows):
            self.assertEqual(assess("r", (*cards, cards[0], ("old", "ready", 36, 37))),
                             ("supported", ("before",) * 3))

    def test_edges(self):
        first, ack, ready, read = self.rows
        self.assertEqual(assess("r", (first, ack, ("r", "ready", 5, 7), read)),
                         ("unresolved", ("before", "before", "uncertain")))
        self.assertEqual(assess("r", (first, ("r", "ready", 8, 9), read)),
                         ("contradicted", ("missing", "missing", "excluded")))
        self.assertEqual(assess("r", (first, read)), ("unresolved", ("missing",) * 3))

    def test_conflict_invalid(self):
        ambiguous = (*self.rows, ("r", "ready", 5, 7))
        self.assertEqual(assess("r", ambiguous), ("unresolved", ("before", "conflict", "conflict")))
        with self.assertRaises(ValueError):
            assess("r", (*self.rows, ("r", "ready", 7, 5)))


if __name__ == "__main__":
    unittest.main()
