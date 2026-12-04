import itertools
import unittest

from route import STAGES, outcome, layout


class Review(unittest.TestCase):
    def setUp(self):
        self.design = (40, (18, 22), (60, 64), (200, 204), (204, 207), (207, 210))
        self.cards = tuple(("r1", s, 2 * (i + 1)) for i, s in enumerate(STAGES))

    def test_layout(self):
        self.assertTrue(layout(self.design))
        for index, interval in ((1, (38, 42)), (2, (60, 63)),
                                (3, (200, 205)), (4, (203, 207)),
                                (5, (206, 210))):
            changed = list(self.design)
            changed[index] = interval
            self.assertFalse(layout(changed), changed)

    def test_coverage(self):
        for bits in itertools.product((0, 1), repeat=5):
            cards = [card for bit, card in zip(bits, self.cards) if bit]
            prefix = bits.index(0) if 0 in bits else 5
            isolated = tuple(s for s, bit in zip(STAGES[prefix+1:], bits[prefix+1:]) if bit)
            self.assertEqual(outcome(self.design, "r1", cards), (prefix == 5, prefix, isolated))

    def test_permutations(self):
        for order in itertools.permutations(self.cards):
            replay = (*order, order[0], ("r0", "data", 9))
            self.assertEqual(outcome(self.design, "r1", replay), (True, 5, ()))

    def test_disagreement(self):
        wrong = self.cards[:2] + (("r1", "construct", 4),) + self.cards[3:]
        self.assertEqual(outcome(self.design, "r1", wrong), (False, 2, ("main", "archive")))
        two = (*self.cards, ("r1", "data", 5))
        self.assertEqual(outcome(self.design, "r1", two), (False, 1, STAGES[2:]))
        self.assertEqual(outcome(self.design, "r2", self.cards), (False, 0, ()))
        wrong_layout = self.design[:-1] + ((206, 210),)
        self.assertEqual(outcome(wrong_layout, "r1", self.cards), (False, 5, ()))
        with self.assertRaises(ValueError):
            outcome(self.design, "r1", (*self.cards, ("r1", "unknown", 0)))


if __name__ == "__main__":
    unittest.main()
