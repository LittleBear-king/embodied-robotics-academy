import itertools
import unittest

from handoff import review


class HandoffReview(unittest.TestCase):
    def test_orders(self):
        accepted = []
        for actions in itertools.permutations("ABCD"):
            order = "".join(actions)
            i = order.index
            expected = i("A") < i("C") < i("D") and i("B") < i("D")
            loose, held = review(order, False), review(order, True)
            self.assertEqual(loose[0], expected)
            self.assertEqual(held[0], expected)
            self.assertEqual(loose[2][-1], "1")
            self.assertEqual(held[2][-1], "1")
            if expected:
                accepted.append(order)
                self.assertEqual(loose[1], "unknown")
                self.assertEqual(held[1], "continuous")
        self.assertEqual(accepted, ["ABCD", "ACBD", "BACD"])

    def test_traces(self):
        self.assertEqual(review("ABCD", False), (True, "unknown", "1???1"))
        self.assertEqual(review("BACD", True), (True, "continuous", "11111"))
        self.assertEqual(review("ACDB", False), (False, "wrong-value", "1??01"))
        self.assertEqual(review("BCAD", True), (False, "continuous", "11111"))

    def test_binding(self):
        self.assertFalse(review("DBCA", False)[0])
        self.assertFalse(review("ADBC", False)[0])
        self.assertFalse(review("CABD", True)[0])

    def test_invalid(self):
        for sequence in ("ABC", "AAAAD", "XABC", "ABBC"):
            with self.assertRaises(ValueError):
                review(sequence, False)


if __name__ == "__main__":
    unittest.main()
