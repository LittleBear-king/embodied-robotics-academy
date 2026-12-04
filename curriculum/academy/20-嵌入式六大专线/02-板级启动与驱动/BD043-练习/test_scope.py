import itertools
import unittest

from scope import decide


class ScopeReview(unittest.TestCase):
    def test_matrix(self):
        for selected, boundary, policy, persistence, result in itertools.product(
                (False, True), ("held", "closed", "unknown"),
                ("strict", "carry"), (False, True), (False, True)):
            expected = {
                ("held", "strict"): "eligible",
                ("held", "carry"): "eligible",
                ("closed", "strict"): "not-continuous",
                ("closed", "carry"): "eligible" if persistence else "persistence-missing",
                ("unknown", "strict"): "boundary-unverified",
                ("unknown", "carry"): "boundary-unverified",
            }[boundary, policy]
            if not selected:
                expected = "selection-unverified"
            elif expected == "eligible":
                expected = "associated" if result else "result-unverified"
            self.assertEqual(decide(selected, boundary, policy, persistence, result), expected)

    def test_confusable(self):
        self.assertEqual(decide(True, "held", "strict", False, True), "associated")
        self.assertEqual(decide(True, "closed", "strict", True, True), "not-continuous")
        self.assertEqual(decide(True, "closed", "carry", True, True), "associated")
        self.assertEqual(decide(True, "closed", "carry", False, True), "persistence-missing")

    def test_missing(self):
        self.assertEqual(decide(False, "held", "strict", True, True), "selection-unverified")
        self.assertEqual(decide(True, "unknown", "carry", True, True), "boundary-unverified")
        self.assertEqual(decide(True, "held", "carry", True, False), "result-unverified")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            decide(True, "new", "strict", False, True)
        with self.assertRaises(ValueError):
            decide(1, "held", "strict", True, True)


if __name__ == "__main__":
    unittest.main()
