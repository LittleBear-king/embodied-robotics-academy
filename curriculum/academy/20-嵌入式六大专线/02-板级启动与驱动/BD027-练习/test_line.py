import itertools
import unittest

from line import evaluate


class SharedReview(unittest.TestCase):
    def test_table(self):
        expected = (
            ((True, False, None), (True, False, "low"), (False, False, "high")),
            ((True, False, "low"), (True, False, "low"), (False, True, "conflict")),
            ((False, False, "high"), (False, True, "conflict"), (False, False, "high")),
        )
        for i, j, bias, settled in itertools.product(range(3), range(3), (False, True), (False, True)):
            shared, conflict, symbol = expected[i][j]
            if symbol is None:
                symbol = "high" if bias and settled else "unknown"
            self.assertEqual(evaluate("ZLH"[i], "ZLH"[j], bias, settled), (shared, conflict, symbol))

    def test_release(self):
        self.assertEqual(evaluate("L", "L", True, True)[-1], "low")
        self.assertEqual(evaluate("Z", "L", True, True)[-1], "low")
        self.assertEqual(evaluate("Z", "Z", True, False)[-1], "unknown")
        self.assertEqual(evaluate("Z", "Z", True, True)[-1], "high")

    def test_nonidentifiability(self):
        self.assertEqual(evaluate("Z", "Z", True, True), (True, False, "high"))
        self.assertEqual(evaluate("H", "Z", True, True), (False, False, "high"))
        self.assertEqual(evaluate("H", "L", True, True), (False, True, "conflict"))

    def test_invalid(self):
        for row in (("LOW", "Z", True, True), ("Z", "?", False, True), ("Z", "L", 1, True)):
            with self.assertRaises(ValueError):
                evaluate(*row)


if __name__ == "__main__":
    unittest.main()
