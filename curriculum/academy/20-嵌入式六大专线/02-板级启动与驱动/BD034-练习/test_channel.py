import itertools
import unittest

from channel import classify


class ChannelReview(unittest.TestCase):
    def test_grid(self):
        for blocked, sent, covered, reply in itertools.product(
                (False, True), (False, True), (False, True), (False, True)):
            rows = [("r", role, tick) for enabled, role, tick in (
                (blocked, "blocking", 4), (sent, "sent", 2),
                (covered, "coverage", 8), (reply, "reply", 6)) if enabled]
            if blocked and sent:
                expected = "conflict"
            elif not sent:
                expected = "admission-blocked" if blocked else "insufficient"
            else:
                expected = {(False, False): "insufficient", (False, True): "matched",
                            (True, False): "no-matched-reply", (True, True): "matched"}[covered, reply]
            self.assertEqual(classify("r", rows), expected)

    def test_boundaries(self):
        start = (("r", "sent", 4), ("r", "coverage", 8))
        self.assertEqual(classify("r", (*start, ("r", "reply", 4))), "no-matched-reply")
        self.assertEqual(classify("r", (*start, ("r", "reply", 8))), "matched")
        self.assertEqual(classify("r", (*start, ("r", "reply", 9))), "no-matched-reply")
        self.assertEqual(classify("r", (("r", "blocking", 3),)), "insufficient")
        self.assertEqual(classify("r", (("r", "sent", 5), ("r", "coverage", 8))), "insufficient")

    def test_order_and_scope(self):
        cards = (("r", "sent", 2), ("old", "reply", 6), ("r", "coverage", 8), ("old", "blocking", 4))
        for order in itertools.permutations(cards):
            self.assertEqual(classify("r", (*order, order[0])), "no-matched-reply")
        self.assertEqual(classify("r", (*cards, ("r", "sent", 3))), "conflict")

    def test_bad_data(self):
        for card in (("r", "sent", True), ("r", "status-only", 6), ("r", "reply", -1)):
            with self.assertRaises(ValueError):
                classify("r", [card])


if __name__ == "__main__":
    unittest.main()
