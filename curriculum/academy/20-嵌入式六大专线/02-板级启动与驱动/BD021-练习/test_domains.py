import itertools
import unittest

from domains import compare, distinguish


class DomainReview(unittest.TestCase):
    def test_bit_oracle(self):
        for ref, seen, mask in itertools.product(range(16), repeat=3):
            expected = sum(2**i for i in range(4)
                           if mask // 2**i % 2 and seen // 2**i % 2 != ref // 2**i % 2)
            result = ("not-comparable", None) if not mask else ("differs" if expected else "agrees", expected)
            self.assertEqual(compare("D", mask, ref, "r", ("r", "after", seen, 15)), result)

    def test_evidence(self):
        post = ("r", "after", 0, 15)
        self.assertEqual(compare("K", 5, 5, "r", post, ("r", "before", 8, 15)), ("agrees", 0))
        for prior in (None, ("r0", "before", 8, 15), ("r", "after", 8, 15), ("r", "before", 8, 1)):
            self.assertEqual(compare("K", 5, 5, "r", post, prior), ("no-baseline", None))
        for bad in (None, ("r0", "after", 0, 15), ("r", "later", 0, 15), ("r", "after", 0, 1)):
            self.assertEqual(compare("D", 5, 5, "r", bad), ("no-observation", None))
        self.assertEqual(compare("Q", 5, 0, "r", post), ("unresolved", None))

    def test_path(self):
        core = ("r", "after", 0, 15)
        self.assertEqual(compare("D", 5, 5, "r", core), ("differs", 5))
        self.assertEqual(compare("D", 3, 2, "r", ("r", "after", 7, 15)), ("differs", 1))
        self.assertEqual(compare("K", 6, 3, "r", ("r", "after", 3, 15)), ("no-baseline", None))

    def test_predictions(self):
        self.assertFalse(distinguish(5, 5, 5))
        self.assertFalse(distinguish(8, 0, 5))
        self.assertTrue(distinguish(5, 8, 5))
        self.assertFalse(distinguish(3, 12, 0))


if __name__ == "__main__":
    unittest.main()
