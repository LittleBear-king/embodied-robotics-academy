import itertools
import unittest

from board import review

DESIGN = {("left", "slot"): "green", ("right", "slot"): "sand"}


class TopologyReview(unittest.TestCase):
    def test_truth_grid(self):
        for prepared, presence, identity in itertools.product(
                (False, True), (False, True), ((), ("green",), ("sand",), ("green", "sand"))):
            adapters = [("r", "left")] if prepared else []
            cards = []
            if presence:
                cards.append(("r", "left", "slot", "presence", None))
            cards.extend(("r", "left", "slot", "identity", v) for v in identity)
            wanted = ("path-unverified" if not prepared else
                      "identity-conflict" if len(identity) > 1 else
                      "matches" if identity == ("green",) else
                      "differs" if identity == ("sand",) else
                      "presence-only" if presence else "no-evidence")
            self.assertEqual(dict(review(DESIGN, "r", adapters, cards))[("left", "slot")], wanted)

    def test_permutation(self):
        cards = (("r", "left", "slot", "identity", "green"), ("r", "right", "slot", "identity", "sand"),
                 ("old", "left", "slot", "identity", "sand"), ("r", "right", "slot", "presence", None))
        paths = [("r", "left"), ("old", "right")]
        for order in itertools.permutations(cards):
            self.assertEqual(review(DESIGN, "r", paths, (*order, order[0])),
                             ((("left", "slot"), "matches"), (("right", "slot"), "path-unverified")))

    def test_exclusion(self):
        cards = (("r", "left", "other", "identity", "green"), ("r", "right", "slot", "identity", "green"))
        self.assertEqual(review(DESIGN, "r", [("r", "left"), ("r", "right")], cards),
                         ((("left", "slot"), "no-evidence"), (("right", "slot"), "differs")))

    def test_bad_role(self):
        with self.assertRaises(ValueError):
            review(DESIGN, "r", [("r", "left")], [("r", "left", "slot", "ready", "green")])


if __name__ == "__main__":
    unittest.main()
