import itertools
import unittest

from cancel import replay


class OwnershipReview(unittest.TestCase):
    def test_full_permutations(self):
        for order in itertools.permutations("KOWVP"):
            i = order.index
            publication = i("P") < min(i("K"), i("W"))
            self.assertEqual(replay("r", [("r", event) for event in order]),
                             (True, (), publication, not publication))

    def test_coverage(self):
        for bits in itertools.product((False, True), repeat=4):
            choice = {label for label, bit in zip("KOWV", bits) if bit}
            rows = [("r", item) for item in "KOWV" if item in choice]
            active = tuple(item for item in "OWV" if item not in choice)
            self.assertEqual(replay("r", rows), ("K" in choice, active, False, False))

    def test_scope_and_repeats(self):
        self.assertEqual(replay("r", (("r", "K"), ("r", "O"), ("r", "W"), ("old", "V"))),
                         (True, ("V",), False, False))
        self.assertEqual(replay("r", (("r", "O"), ("r", "O"), ("r", "K"))),
                         (True, ("W", "V"), False, True))
        self.assertEqual(replay("r", (("r", "P"), ("r", "K"), ("r", "O"), ("r", "W"), ("r", "V"))),
                         (True, (), True, False))

    def test_bad_role(self):
        with self.assertRaises(ValueError):
            replay("r", [("r", "guess")])


if __name__ == "__main__":
    unittest.main()
