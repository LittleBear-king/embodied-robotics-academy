import itertools
import unittest

from validity import review


class RecoveryReview(unittest.TestCase):
    def test_grid(self):
        for path, config, policy, coverage in itertools.product(
                (False, True), (False, True), ("retain", "fresh", "unknown"),
                ((), ("old",), ("r",), ("old", "r"))):
            cards = [(epoch, "assembly", "schema", True) for epoch in coverage]
            if not path:
                expected = "path-unverified"
            elif not config:
                expected = "configuration-unverified"
            elif policy == "unknown":
                expected = "policy-unestablished"
            elif "r" in coverage:
                expected = "current-paper-witness"
            elif policy == "retain" and "old" in coverage:
                expected = "prior-paper-applicable"
            else:
                expected = "evidence-needed"
            self.assertEqual(review("r", "assembly", "schema", path, config, policy, cards), expected)

    def test_bindings(self):
        cards = (("r", "other", "schema", True), ("r", "assembly", "other", True),
                 ("r", "assembly", "schema", False), ("old", "assembly", "schema", True))
        self.assertEqual(review("r", "assembly", "schema", True, True, "fresh", cards), "evidence-needed")
        self.assertEqual(review("r", "assembly", "schema", True, True, "retain", cards), "prior-paper-applicable")

    def test_order(self):
        cards = (("r", "assembly", "schema", True), ("old", "assembly", "schema", True),
                 ("r", "other", "schema", True), ("r", "assembly", "schema", 1))
        for order in itertools.permutations(cards):
            self.assertEqual(review("r", "assembly", "schema", True, True, "retain", (*order, order[0])),
                             "current-paper-witness")

    def test_policy(self):
        with self.assertRaises(ValueError):
            review("r", "assembly", "schema", False, False, "guessed", ())


if __name__ == "__main__":
    unittest.main()
